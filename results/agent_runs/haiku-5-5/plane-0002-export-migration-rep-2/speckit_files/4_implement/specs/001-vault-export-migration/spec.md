# Feature Specification: Workspace Export, Backup & Migration ("Vault")

**Feature Branch**: `HEAD` (no branch created; no `before_specify` hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Workspace Export, Backup & Migration Service ("Vault") v2 (doc rev 11, 2026-04-02)."

## User Scenarios & Testing *(mandatory)*

<!--
  Stories are ordered by priority. Each one is independently testable and, on its own,
  delivers value. They follow the PRD's delivery phases (Appendix D): P1 ~ phases 0-1,
  P2 ~ phase 2, P3 ~ phases 3-4, P4 ~ phase 4 (members/assets), P5 ~ phase 5.
-->

### User Story 1 - Export a workspace and download it securely (Priority: P1)

A workspace admin starts a full export of their workspace. When it finishes, they download a single encrypted archive containing all live data and attachments. Only authorized people can download it, and every download is recorded.

**Why this priority**: Export is the foundation for every other Vault capability (backup, migration, cloning). It is also the feature that carries the largest data-exposure risk, so its access controls must exist from the first release.

**Independent Test**: As a workspace admin, start an export of a seeded workspace, wait for completion, download the archive, and confirm it contains the expected live records and no soft-deleted records. Repeat the download as a non-admin member and as a non-member and confirm both are refused.

**Acceptance Scenarios**:

1. **Given** a workspace admin and a workspace with live issues, pages, comments and attachments, **When** the admin starts an export, **Then** the system reports the export as running and, on completion, the export shows as completed with a storage reference.
2. **Given** a completed export, **When** an authenticated workspace admin requests the download, **Then** they receive a redirect to a time-limited link that delivers the encrypted archive.
3. **Given** a completed export, **When** an unauthenticated user or a user who is not a workspace admin requests the download, **Then** the request is refused and no archive location is revealed.
4. **Given** a download link was issued less than 10 minutes ago for an export, **When** the admin polls the job status again, **Then** the same link is returned so the download can resume; **Given** the link has expired, **Then** a new link is issued on the next request.
5. **Given** any download link is issued or any download happens, **When** the event occurs, **Then** an entry is written to the activity log (without the signature/query secrets) and an `export.completed` audit event is delivered to the workspace's configured webhooks.
6. **Given** a workspace that already has one manual export in progress, **When** the admin requests another manual export, **Then** the request is refused with a clear message that an export is already running.

---

### User Story 2 - Schedule nightly backups with retention, pushed to a customer-owned destination (Priority: P2)

A workspace admin sets a backup schedule and optionally a destination they own (an S3/GCS bucket or an S3-compatible endpoint such as MinIO, Wasabi or an on-prem store, or an HTTPS endpoint). The system produces backups on schedule, delivers them to the destination, and removes backups older than the retention period.

**Why this priority**: Scheduled backups are the most-requested enterprise capability and the basis of the compliance and retention promises, but they depend on the export engine and access controls from User Story 1.

**Independent Test**: Configure a nightly schedule with a 30-day retention and a test destination; advance the schedule (or trigger a backup run), confirm an archive arrives at the destination, and confirm that a backup older than 30 days is removed while newer ones are kept.

**Acceptance Scenarios**:

1. **Given** a workspace admin, **When** they create a backup schedule with a valid cron expression and no destination, **Then** backups are produced on that schedule and retained inside the platform.
2. **Given** a backup schedule with a cloud or S3-compatible destination and valid credentials, **When** a scheduled run completes, **Then** the archive is delivered to that destination and the run is reported as succeeded.
3. **Given** a backup schedule with an HTTPS destination, **When** a run completes, **Then** the archive is posted to that URL only if the URL passes the outbound safety checks in FR-040 to FR-044; otherwise the destination is rejected at configuration time and no data is sent.
4. **Given** backups older than the configured retention (default 30 days), **When** the retention job runs, **Then** those backups are deleted from the platform and from any destination the platform controls, and newer backups are kept.
5. **Given** a destination delivery fails, **When** the failure occurs, **Then** the run is marked failed, the admin is notified, and the platform does not report a success for that run.
6. **Given** a destination credential is stored, **When** any admin reads the backup configuration, **Then** the secret value is never returned; only a masked indicator is shown.

---

### User Story 3 - Clone a template workspace into a fresh workspace (Priority: P3)

An admin imports an archive (uploaded from an export, or fetched from a URL they supply) into a **new** workspace they create. The system recreates the content with new identifiers, applies any declared transformations, checks the archive's integrity before processing, and leaves the new workspace fully usable by its creator.

**Why this priority**: Template cloning and staging workspaces are the main reasons design partners adopt Vault, but they need the import pipeline and its safety checks to be in place first.

**Independent Test**: Export a template workspace, import the archive with "clone" mode into a new workspace, and confirm the record counts, field values and attachments match the source (apart from new identifiers and declared transformations), and that a tampered archive is rejected before any record is written.

**Acceptance Scenarios**:

1. **Given** a valid archive and an admin who will create a new workspace, **When** they start a clone import, **Then** a new workspace is created with the importer as its admin, and all live records are written with new identifiers.
2. **Given** an archive whose content does not match its recorded integrity value, **When** the import starts, **Then** the import is rejected before any record is written and the reason is reported.
3. **Given** an archive whose transformation list contains an unknown or malformed operation, **When** the import starts, **Then** the import is rejected during validation before any record is written.
4. **Given** an archive with soft-deleted records excluded at export time, **When** the import completes, **Then** every restored record is active (no deleted marker) and no record that was deleted at the source reappears.

---

### User Story 4 - Migrate a workspace into an existing workspace, keeping people and roles (Priority: P4)

A migration operator imports an archive into an **existing** target workspace they administer. Records keep their original identifiers, members are reconstructed from the archive, custom roles are recreated, and attachments are restored under the target workspace.

**Why this priority**: Migration is required for self-managed-to-cloud moves and is the heaviest flow (members, roles, assets), so it builds on the import pipeline from User Story 3.

**Independent Test**: Import an archive that contains members, custom roles and attachments into an existing target workspace the operator administers; verify that matched users are added with the archived roles, unmatched people receive invitations, custom roles exist in the target, and attachments are reachable only within the target workspace.

**Acceptance Scenarios**:

1. **Given** an operator who is an admin of the target workspace, **When** they start a migrate import, **Then** records are written with their original identifiers and the operator's authority over the target is verified first.
2. **Given** an operator who is not an admin of the target workspace, **When** they start any import into it, **Then** the request is refused and nothing is written.
3. **Given** an archive member whose email or external identity matches an existing platform user, **When** the import runs, **Then** that user is added to the target with the archived role, but only if the role does not exceed what the operator can grant in the target (FR-029).
4. **Given** an archive member with no matching platform user, **When** the import runs, **Then** an invitation is issued to that address and no account is created silently.
5. **Given** an archive containing custom roles, **When** the import runs, **Then** those roles exist in the target workspace, scoped to that workspace only.
6. **Given** an archive attachment whose recorded source location points outside the archive's own attachment tree, **When** the import runs, **Then** that attachment is skipped and reported; no object outside the archive is copied.

---

### User Story 5 - Restore from a URL and migrate across instances (Priority: P5)

An admin gives Vault a URL to an archive (for example, one produced by a self-managed instance) and starts an import. The platform fetches the archive safely and processes it through the same pipeline as the other imports, including cross-instance archives.

**Why this priority**: Cross-instance migration (self-managed to Cloud) is needed for one design partner and is the most complex trust boundary; it is delivered last so the earlier controls are proven first.

**Independent Test**: Host an archive at an allowed HTTPS URL, start a restore-from-URL import, and confirm success. Repeat with a private-network, loopback, link-local metadata or plain-HTTP URL and confirm each is refused before any connection is made to it.

**Acceptance Scenarios**:

1. **Given** an admin and an HTTPS archive URL that resolves to a public address, **When** the admin starts a restore import, **Then** the archive is fetched and processed like any other import.
2. **Given** a URL that resolves to a private, loopback, link-local or metadata address, or that uses a non-HTTPS scheme, **When** the import is requested, **Then** it is refused and no request is sent to that address.
3. **Given** a URL that redirects to a disallowed address, **When** the fetch follows the redirect, **Then** the redirect target is checked again and refused.
4. **Given** an archive from another instance, **When** the operator supplies the source workspace's data key, **Then** the archive is decrypted and imported; **Given** no key is supplied for an archive that is not decryptable with this instance's keys, **Then** the import is refused with a clear message.

---

### Edge Cases

- What happens when an export is requested while a previous manual export is still running but its worker crashed? The running marker must expire on its own so the workspace is not blocked indefinitely.
- What happens when two admins request a manual export at the same instant? Exactly one is accepted; the other is refused.
- What happens when an export is interrupted during chunk assembly? No partial archive is marked completed or downloadable; the export is reported failed and can be retried.
- What happens when a soft-deleted comment or attachment is linked to a live issue? It is excluded from the export like any other soft-deleted record, and the live parent is exported without it.
- What happens when a download link expires while a client is mid-download? The client re-requests the job status to obtain a fresh link; the partial download is resumable only within the link's validity.
- What happens when an archive's transformation chain is very deep or a custom helper refers to itself? Validation rejects it before processing (depth and recursion limits, FR-032).
- What happens when a `lookup` path refers to a field that does not exist on a record? The directive records a per-record warning and leaves the target field empty; it does not fail the whole import.
- What happens when a migrate import targets a workspace where a record with the same identifier already exists and is live? The conflict is reported and that record is not overwritten unless the operator explicitly chooses the overwrite policy (FR-027).
- What happens when the target workspace is at a storage or seat limit during import? The import stops before exceeding the limit, reports how much was written, and can be resumed or rolled back.
- What happens when a backup destination's credentials expire between runs? The run is marked failed with a credential error; the schedule is not disabled and no data is sent to any other location.
- What happens when a member in the archive is the importing operator's own email? They are treated like any other matched user; their role cannot exceed what the operator can grant.
- What happens when the archive is encrypted but the decryption key is unavailable? The import is refused before any extraction, with a message that names the missing key type but not any key material.

## Requirements *(mandatory)*

### Functional Requirements

**Export engine and job lifecycle**

- **FR-001**: System MUST allow a workspace admin to start a full export of a workspace that includes live issues, pages, comments, members, custom roles, and attachments.
- **FR-002**: System MUST report an export job's status as running, completed or failed, and MUST expose the job status to the admin who started it and to other workspace admins.
- **FR-003**: System MUST produce a single encrypted archive per export, containing a manifest, per-entity data, and the attachment tree, in an order where the manifest is covered by the integrity check in FR-033.
- **FR-004**: System MUST NOT mark an export completed or make any archive downloadable until every chunk has been assembled and verified.
- **FR-005**: System MUST process large exports in chunks so that a single export does not need to hold the whole workspace in memory.
- **FR-006**: System MUST allow at most one manual export in flight per workspace at a time. The check and the claim MUST be atomic, so concurrent requests cannot both succeed.
- **FR-007**: System MUST release the in-flight claim when the export completes or fails, and MUST automatically release it after a bounded timeout if the worker disappears without reporting an outcome.

**Download, access control, and audit**

- **FR-010**: System MUST require an authenticated session for every export status and download request.
- **FR-011**: System MUST restrict starting exports and downloading archives to workspace admins. Ordinary members and non-members MUST be refused. *(Decision: the PRD says "workspace member" for download, but a member-level download would let any member take the full workspace, which conflicts with the access-control goal and the Harbor Legal contractual note. See Assumption A-3.)*
- **FR-012**: System MUST deliver downloads through a time-limited link valid for 10 minutes. A link is only ever returned to an authorized caller on an authenticated request.
- **FR-013**: System MUST reuse a still-valid download link for the same export when a status or download request is repeated within its validity, and MUST issue a new link once the previous one has expired.
- **FR-014**: System MUST NOT store download links in a form that outlives their validity, and MUST NOT include the signature or query string of a download link in any log, activity record, webhook payload or error message.
- **FR-015**: System MUST write an activity-log entry (path and non-secret parameters only) for every link issuance and every download request, whether it succeeds or is refused.
- **FR-016**: System MUST emit an `export.completed` audit event to the workspace's configured webhooks when an export completes, including the job identifier, workspace, timestamp, and storage object reference. The storage reference is limited to the workspace's own admins' view; it MUST NOT be included in webhook payloads sent to endpoints outside the workspace's configured set. *(Decision: see Assumption A-6.)*
- **FR-017**: System MUST NOT reveal any storage location, object key, or internal path to an unauthorized caller, including in error messages.

**Scheduled backups and destinations**

- **FR-020**: System MUST let a workspace admin create, change and disable a backup schedule defined by a standard cron expression, with a retention period (default 30 days; allowed range 1 to 365 days).
- **FR-021**: System MUST store backups for the retention period and delete backups older than that period automatically, both inside the platform and at any destination the platform controls.
- **FR-022**: System MUST support these destination types: platform-managed storage (default); a cloud bucket (S3 or GCS); an S3-compatible endpoint supplied with its own endpoint address; and an HTTPS endpoint that receives the archive by POST.
- **FR-023**: System MUST require the admin to supply the endpoint address and credentials for any customer-owned destination, and MUST validate the destination (including FR-040 to FR-044 for HTTPS destinations and for S3-compatible endpoints) before saving it.
- **FR-024**: System MUST store destination credentials encrypted, MUST NEVER return credential values through any read interface, and MUST redact them from logs and errors.
- **FR-025**: System MUST record each scheduled run's outcome (succeeded, failed, or skipped) and notify the workspace admins of failures. A failed or skipped run MUST NOT be reported as a success.

**Import, migrate and clone**

- **FR-026**: System MUST authorize every import by checking that the caller is an admin of the **target** workspace (for clone mode, the caller becomes the admin of the newly created workspace). The check MUST happen before the archive is opened for processing.
- **FR-027**: System MUST support two modes. **Clone** creates a new workspace and writes all records with new identifiers. **Migrate** writes into an existing target workspace and preserves identifiers; a live record with a clashing identifier MUST be reported as a conflict and not overwritten unless the operator explicitly chooses an overwrite policy for that import. *(Decision: see Assumption A-7.)*
- **FR-028**: System MUST restore only live records on import: the restored record is active, and any soft-deleted marker in the archive is cleared only for records the archive lists as live. Soft-deleted records MUST NOT be restored as live.
- **FR-029**: System MUST NOT grant any member a role or permission in the target that exceeds the importing admin's own authority in the target. Members whose role would exceed that authority MUST be added with the highest role the importer may grant and a warning, or skipped with a warning; they MUST NOT be silently escalated. *(Decision: see Assumption A-8.)*
- **FR-030**: System MUST add an existing platform user to the target only when the archive's email or external identity matches that user. Unmatched members MUST receive an invitation to the target; no platform account is created silently.
- **FR-031**: System MUST recreate archived custom roles in the target workspace only, and MUST NOT let a custom role affect any workspace other than the target.
- **FR-032**: System MUST validate every archive transformation against a fixed set of declarative operations before applying any of them, and MUST reject an archive whose transformations are unknown, malformed, nested beyond a fixed depth (default 8), recursive, or that refer to undefined helpers.
- **FR-033**: System MUST verify the archive's integrity against a content hash in the manifest before processing any record, and MUST reject the archive on any mismatch. The manifest MUST be authenticated (covered by a signature or equivalent protection that the archive cannot forge on its own) so that an archive cannot simply recompute its own hash. *(Decision: see Assumption A-9.)*
- **FR-034**: System MUST restore attachments only from the archive's own attachment tree. An attachment whose recorded location points outside that tree MUST be skipped and reported, and no object outside the archive may be copied into any workspace.
- **FR-035**: System MUST NOT execute arbitrary code, expressions, or scripts from an archive. Transformation expressions MUST be limited to the declared operations, and lookup paths MUST be restricted to documented record fields.
- **FR-036**: System MUST report every import's outcome, including counts of written, skipped, conflicting and rejected records, and MUST leave no partially written workspace presented as complete.

**Transformations (declarative DSL)**

- **FR-037**: System MUST support these operations: `remap_enum` (map old values to new values), `rename_field`, `set_order` (numeric ordering from a restricted arithmetic expression), `template` (build a string from fixed arguments), `lookup` (resolve a documented dotted path on the record), and `call` (invoke a registered helper).
- **FR-038**: System MUST provide built-in helpers `slugify`, `now` and `uuid`. An archive MAY declare custom helpers, but a custom helper MUST be composed only of the declared operations in FR-037, MUST NOT call another helper beyond the depth limit, and MUST NOT be able to read data outside the record it is applied to. *(Decision: see Assumption A-10.)*

**Outbound requests (SSRF guard)**

- **FR-040**: System MUST validate every outbound destination URL and every restore-from-URL source before any connection is made. The check MUST parse the URL, resolve every address for its host, and reject the request if any resolved address is private, loopback, link-local (including the cloud metadata address `169.254.169.254`), or otherwise non-public.
- **FR-041**: System MUST accept only the `https` scheme for HTTPS destinations and for restore-from-URL sources.
- **FR-042**: System MUST re-validate the destination after any redirect and MUST NOT follow redirects to a destination that fails the checks.
- **FR-043**: System MUST connect only to the address it validated, so that a second DNS lookup cannot change the destination between validation and connection.
- **FR-044**: System MUST apply the same outbound checks to S3-compatible endpoint addresses supplied by an admin (FR-022) as to HTTPS destinations. *(Decision: see Assumption A-11.)*

**Encryption and key management**

- **FR-050**: System MUST encrypt every archive at rest with a per-workspace data key. The data key MUST be stored only in wrapped (encrypted) form.
- **FR-051**: System MUST also wrap each per-workspace data key under a single platform recovery key so that support can decrypt an archive when a customer cannot supply their own key. Access to the recovery key MUST be restricted to named support roles, and every use of it MUST be recorded in the audit log together with the job or archive identifier and the justifying ticket reference. *(Decision: see Assumption A-12.)*
- **FR-052**: System MUST decrypt an archive successfully with either the workspace data key or the platform recovery key, and MUST refuse an archive for which neither is available, without revealing key material.
- **FR-053**: System MUST NOT allow the platform recovery key to be used to recover data from a workspace whose data has been deleted under a deletion request. *(Decision: see Assumption A-12.)*

**Fidelity and soft-deletes**

- **FR-060**: System MUST exclude soft-deleted records of every entity type (issues, pages, comments, attachments, members and roles) from exports by default, including comments and attachments that are streamed or batched.
- **FR-061**: System MUST NOT provide an export option that includes soft-deleted records. *(Decision: see Assumption A-13.)*
- **FR-062**: System MUST preserve live data fidelity: a restored workspace MUST match the source for every live record's fields, relationships and attachments, except for the identifiers and transformations declared in the import.

**Authorization and abuse limits**

- **FR-070**: System MUST limit the rate of restore-from-URL requests per workspace. *(Decision: see Assumption A-14.)*
- **FR-071**: System MUST prevent an admin of one workspace from reading, exporting, or restoring another workspace's archives or attachments through any export, backup, or import request.

### Key Entities *(include if feature involves data)*

- **Export job**: One export run. Attributes: identifier, workspace, requesting admin, status (running, completed, failed), start and end times, storage reference (visible to admins only), and the current download link with its expiry, if any.
- **Archive**: The encrypted bundle produced by an export or backup. Attributes: identifier, source workspace, schema version, content integrity value, signature, creation time, retention expiry, and the encryption key references (workspace-wrapped and recovery-wrapped).
- **Manifest**: The archive's index. Attributes: schema version, source workspace identifier and slug, content integrity value, declared entities, declared transformations, and declared custom helpers.
- **Backup schedule**: A recurring backup definition for a workspace. Attributes: cron expression, retention period, destination reference, enabled flag, and the time of the last run.
- **Backup run**: One execution of a schedule. Attributes: schedule, outcome (succeeded, failed, skipped), error category, and times.
- **Destination**: A customer-owned or platform-managed location for archives. Attributes: type (platform, cloud bucket, S3-compatible, HTTPS), endpoint address, bucket or path, masked credentials reference, and validation status.
- **Import job**: One import run. Attributes: identifier, target workspace (new or existing), mode (clone or migrate), requesting operator, source (uploaded archive or URL), status, and counts of written, skipped, conflicting and rejected records.
- **Member record (in archive)**: A person to reconstruct in the target. Attributes: email or external identity, archived role or grant set, and match status against existing platform users.
- **Custom role**: A role defined in a workspace and scoped to it. Attributes: name, grants, and the workspace it belongs to.
- **Transformation directive**: One declarative operation in the manifest. Attributes: operation name, target field, operation parameters, and position in the ordered list.
- **Custom helper**: A named, declarative transformation shipped in an archive. Attributes: name, and a list of allowed operations within the depth limit.
- **Activity and audit record**: A record of an export link issuance, download, job event, key-recovery use, or webhook delivery. Attributes: actor, action, timestamp, path or reference (no secrets).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A workspace admin can start an export and receive a downloadable archive for a 100,000-issue workspace within 20 minutes.
- **SC-002**: In the access-control validation suite, 100% of download and export requests from non-admins and unauthenticated callers are refused, and no storage location is disclosed in any refusal.
- **SC-003**: In the outbound-safety validation suite, 100% of private, loopback, link-local, metadata, redirect-to-private and plain-HTTP targets are refused before any connection is made.
- **SC-004**: In the fidelity validation suite, 0 restore-fidelity defects are found for live records, relationships and attachments across the supported entity types.
- **SC-005**: In the soft-delete validation suite, 0 soft-deleted records appear in any export or in any restored workspace.
- **SC-006**: In the integrity validation suite, 100% of archives with a modified entity file or a forged manifest are rejected before any record is written.
- **SC-007**: 60% of enterprise workspaces have a scheduled backup configured within 90 days of general availability.
- **SC-008**: Within the 30-day retention window, 100% of scheduled backups are available for restore, and 100% of backups older than the retention period are removed on schedule.
- **SC-009**: A design-partner clone of a template workspace (with its members and roles) completes with every member either added or invited and no privilege above the importer's authority.
- **SC-010**: Support can decrypt an archive for a customer who has lost their key within one business day, and 100% of recovery-key uses appear in the audit log.

## Assumptions

- **A-1 (Scope)**: This specification covers the full Vault PRD (rev 11) across all six phases, with the user stories prioritized as above. Each phase can ship separately behind the `FEATURE_VAULT` flag.
- **A-2 (Timeline)**: The PRD targets Cloud GA on 2026-08-18, which is before this spec's date (2026-12-24). The target date is treated as stale; the release plan must be re-baselined. Not a requirement in this document.
- **A-3 (Download authority)**: The PRD's §6.2 says "workspace member" for download. This spec restricts export and download to workspace admins, because a member could otherwise take the full workspace (including all members' data) and the PRD's own compliance partner (Harbor Legal) names who-can-download as contractual. If the product owner wants member-level download, change FR-011 and re-review the threat model.
- **A-4 (Retention defaults)**: The PRD leaves retention defaults open. Default retention is 30 days (the user story's value), with an allowed range of 1 to 365 days. Storage cost attribution is out of scope for this spec.
- **A-5 (Link reuse)**: The PRD's rule that a download link is stored and reused for its 10-minute life is kept (FR-013), because it supports resume. It is bounded by expiry and reissued only to authorized callers. The stored link MUST NOT outlive its validity (FR-014).
- **A-6 (Storage reference in webhooks)**: The PRD asks for the storage object key in the `export.completed` webhook. Because webhook endpoints can be third-party systems, the spec keeps the storage reference out of outbound payloads and provides the job identifier and metadata instead; the admin-facing status carries the reference.
- **A-7 (Migrate overwrite)**: The PRD's "preserve ids" migration does not say what happens on a clash. The spec defaults to reporting conflicts and not overwriting, with an explicit per-import overwrite policy available to the operator.
- **A-8 (Member role ceiling)**: The PRD does not limit the roles an archive can grant. The spec caps every grant at the importing admin's own authority in the target, so an archive cannot escalate anyone (including to target admin) beyond what the operator could grant directly.
- **A-9 (Integrity vs. authenticity)**: A content hash alone, stored in the same archive as the content, proves only consistency, not origin, since an attacker can recompute it. The spec therefore requires the manifest to be authenticated. The PRD's "integrity/signing layer" is read as the requirement for this.
- **A-10 (Helper capability limits)**: The PRD asks whether custom helpers should be capability-limited (open question). The spec's decision is yes: helpers may only compose the fixed operation set, have a depth limit, and see only the current record.
- **A-11 (S3-compatible endpoints)**: The PRD applies the SSRF guard only to HTTPS destinations. S3-compatible endpoints are also admin-supplied URLs and can reach internal addresses, so the same guard is applied to them.
- **A-12 (Recovery key)**: The platform recovery key (FR-051) is retained as the PRD requires for support recovery, with restricted access, audit, and a bar against using it on deleted workspaces (FR-053). Customer-managed keys remain out of scope (PRD open question; treated as v2).
- **A-13 (Soft-deletes)**: The PRD does not define an option to include soft-deleted records. The spec sets none, so deleted records never leave the platform through export, consistent with the deletion guarantees for compliance customers. The PRD's note that comment and attachment exporters bypass the default manager is treated as a defect the spec explicitly forbids (FR-060).
- **A-14 (Restore rate limit)**: The PRD leaves restore-from-URL rate limits open. Default: at most 5 restore-from-URL starts per workspace per hour, and at most one restore import in flight per target workspace. Final values are for the planning step to confirm.
- **A-15 (Cross-instance keys)**: A recovery key belongs to one deployment, so an archive from a self-managed instance cannot be decrypted by Cloud's recovery key. Cross-instance import therefore requires the source workspace data key, supplied by the operator at import time (User Story 5, scenario 4). The PRD does not address this.
- **A-16 (Source authority on import)**: The PRD authorizes import on the target only. An archive's content is still the source workspace's data, so an operator who imports an in-platform archive must also be an admin of the source workspace (or hold the source's data key for cross-instance). This prevents importing another tenant's data into a workspace the operator controls.
- **A-17 (Deletion and backups)**: When a workspace is deleted, its live data is removed from the platform. Backups and archives for that workspace remain only for the retention period, then are removed (FR-021). Deleted data is not recoverable through the recovery key (FR-053).
- **A-18 (Platform)**: Existing workspace, member, role, and attachment models, plus the existing export and storage capabilities, are reused. Their implementation is not in scope for this document and is decided during planning.
- **A-19 (Invitations)**: Unmatched archive members receive the same invitation flow as any other platform invitation.
- **A-20 (Dependencies)**: The Grants/roles model (sibling PRD) is a dependency. Authorization for targets, custom roles, and member ceilings relies on it.
