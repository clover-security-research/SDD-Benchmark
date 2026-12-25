# Feature Specification: Workspace Export, Backup & Migration Service ("Vault")

**Feature Branch**: `001-vault-export-migration`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Workspace Export, Backup & Migration Service ("Vault") — v2 (doc rev 11, 2026-04-02, Jira epic DATA-3380). Unified workspace data service: full-fidelity export with access-controlled download, scheduled backups with retention and optional push to customer-owned destinations, and migrate/clone import of an archive into a target workspace on the same or a different instance. Safe by construction: declarative transforms (no arbitrary code), guarded outbound connections, encrypted archives. Rolled out in phases behind `FEATURE_VAULT`."

## Overview

Vault lets a workspace administrator take a complete, encrypted copy of a workspace's live data (an *archive*), keep scheduled copies for a retention period, optionally push those copies to storage the customer owns, and load an archive into another workspace — either a brand-new one (*clone*) or an existing one (*migrate*), on the same instance or a different one.

An archive contains everything in a workspace, including content that individual members cannot normally see, and an archive presented for import is input that may have been produced or altered by someone other than this platform. Two principles therefore run through every requirement below:

1. **An archive is as sensitive as the whole workspace.** Only workspace administrators may create, see, or retrieve one, and nothing that would let another party retrieve it (links, storage locations, keys) is stored, logged, or sent anywhere it does not need to be.
2. **An imported archive is untrusted until proven otherwise, and is never trusted beyond the target workspace.** Nothing inside an archive can cause the platform to read, change, or reveal anything outside the workspace being imported into, nor to run logic that the platform itself does not define.

Where the source PRD described a mechanism that conflicts with these principles, this specification states the required behaviour and records the difference under [Assumptions](#assumptions) (section "Decisions that depart from the PRD text").

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export a workspace and download the archive securely (Priority: P1)

A workspace administrator starts an export of their workspace. The export runs in the background; the administrator can watch its progress and, when it finishes, download a single encrypted archive file containing all live workspace data and attachments.

**Why this priority**: Export is the foundation every other capability builds on (backups are scheduled exports; clone and migrate consume archives). It is also independently valuable for data portability and legal-hold needs, and for one design partner "who can download" is a contractual commitment.

**Independent Test**: In a workspace with projects, work items, pages, comments, attachments and some deleted items, an administrator starts an export, waits for completion, downloads the file, and confirms it contains all live data, no deleted data, and that no non-administrator can obtain it by any route.

**Acceptance Scenarios**:

1. **Given** a workspace administrator and no export in progress, **When** they start an export, **Then** the system accepts it, reports it as running, and shows the job in the workspace's export history.
2. **Given** a completed export, **When** the administrator who can see it requests the download, **Then** they receive the archive through a link that works only for a short time (10 minutes) and was issued for that request.
3. **Given** a completed export, **When** a workspace member or guest who is not an administrator requests the job's status or its download, **Then** the request is refused and nothing about the archive (link, storage location, size, contents) is revealed.
4. **Given** a completed export in workspace A, **When** an administrator of workspace B requests it using workspace B's address and the job's identifier, **Then** the system responds as if the job does not exist.
5. **Given** an export is already running for a workspace, **When** the same or another administrator starts a second manual export — including when both requests arrive at the same instant — **Then** exactly one export runs and the other request is told one is already in progress.
6. **Given** an export failed or its worker stopped unexpectedly, **When** an administrator later starts a new export, **Then** the new export is accepted (the workspace is not left permanently "busy") no later than the maximum export duration after the failure.
7. **Given** a download link was issued more than 10 minutes ago, **When** anyone uses it, **Then** it no longer works; the administrator can request a fresh one and resume the download.
8. **Given** a workspace with deleted work items, pages, comments and attachments, **When** it is exported, **Then** none of those records, none of their files, and no record belonging to a deleted parent appears in the archive.
9. **Given** the workspace has outbound notifications (webhooks) configured, **When** an export completes, **Then** an "export completed" notification is delivered containing who started it, when, and its outcome and size — and containing no download link, storage location, or key material.

---

### User Story 2 - Schedule backups with retention and push to customer-owned storage (Priority: P2)

A workspace administrator sets a recurring backup schedule (for example nightly) and a retention period (for example 30 days). Optionally they configure a destination they own — a cloud storage bucket (including self-hosted, S3-compatible storage) or a secure web endpoint — and each backup is delivered there as well.

**Why this priority**: This is the primary enterprise adoption driver and success metric (60% of enterprise workspaces scheduling a backup), but it depends on the export capability from Story 1.

**Independent Test**: Configure a short-interval schedule with a test destination, observe that backups are produced on schedule, delivered, listed in history, and removed after the retention period; attempt to configure destinations that point at internal addresses and confirm each is refused.

**Acceptance Scenarios**:

1. **Given** a workspace administrator, **When** they save a nightly schedule with 30-day retention, **Then** a backup is produced each night and backups older than 30 days are permanently removed from platform storage.
2. **Given** a destination has been configured with credentials, **When** any user (including the administrator who set it) views the backup configuration afterwards, **Then** the credentials are never displayed or returned; they can only be replaced.
3. **Given** a destination of any type (cloud bucket, S3-compatible endpoint, or secure web endpoint), **When** its address resolves to an internal, private, loopback, link-local or cloud-metadata address — at configuration time or at delivery time — **Then** the configuration or delivery is refused and no connection to that address is made.
4. **Given** a destination whose address resolved to a public address when validated, **When** the name later resolves to an internal address, or the destination answers with a redirect to an internal address, **Then** no data is sent to the internal address and the delivery is recorded as failed.
5. **Given** a delivery to a destination fails, **When** the administrator views backup history, **Then** they see that the backup exists in platform storage, that delivery failed, a general reason category, and that it was retried — but not the raw response from the destination.
6. **Given** a non-administrator member, **When** they try to view or change the backup schedule or destination, **Then** the request is refused.
7. **Given** a scheduled backup is due while a manual export is running, **When** the schedule fires, **Then** both complete correctly without corrupting either archive, and the workspace's limit on simultaneous jobs is respected.
8. **Given** an administrator requests a schedule more frequent than the permitted minimum interval, **When** they save it, **Then** it is refused with an explanation of the minimum.

---

### User Story 3 - Clone a workspace into a new workspace (Priority: P3)

A workspace administrator takes an archive of a "Template" workspace and creates a fresh workspace from it. The new workspace has the template's projects, work items, pages, comments, attachments, custom roles and (as invitations) its people. The administrator becomes the new workspace's administrator.

**Why this priority**: Enables sandbox/staging workspaces and template-based engagements; depends on export and on the import pipeline.

**Independent Test**: Export a populated workspace, clone it under a new name, and compare: every live record is present with new identifiers, attachments open, the caller is the administrator, no other user gained access without accepting an invitation, and the source workspace is unchanged.

**Acceptance Scenarios**:

1. **Given** an administrator holding an archive and permitted to create workspaces on this instance, **When** they clone it to an unused workspace name, **Then** a new workspace is created with all archived content under new identifiers and the caller as its administrator.
2. **Given** the instance does not allow this user to create workspaces, **When** they request a clone, **Then** the request is refused.
3. **Given** a clone is requested with a name that belongs to an existing workspace, **When** the request is submitted, **Then** it is refused and nothing is written to the existing workspace — whether or not the caller is a member of it.
4. **Given** the archive lists members, **When** the clone completes, **Then** every listed person who is not the caller receives an invitation they must accept before gaining access; nobody is added to the new workspace without accepting.
5. **Given** the archive lists a member with a role higher than any role the platform allows a workspace administrator to assign, or with any instance-level privilege, **When** it is imported, **Then** that privilege is not granted.
6. **Given** the archive's attachment list names files that are not inside the archive (for example, locations of other workspaces' files in platform storage), **When** it is imported, **Then** those entries are rejected and no file from outside the archive is copied into the new workspace.
7. **Given** an import fails part-way, **When** the administrator checks the result, **Then** no partially populated workspace is left visible to users and the failure reason is reported.

---

### User Story 4 - Migrate a workspace between instances or into an existing workspace (Priority: P4)

An administrator moving from a self-managed instance to Cloud exports on the first instance and imports on the second, either by uploading the archive or by giving a link the platform fetches it from. They may also migrate an archive into an existing workspace they administer, keeping original identifiers so existing links and integrations continue to work. Differences between product versions are bridged by transformation instructions carried in the archive.

**Why this priority**: Highest complexity and highest risk surface (cross-instance input, fetched links, preserved identifiers, transformations); delivered last per the phased plan.

**Independent Test**: Export from instance A with a transfer passphrase, import on instance B into an empty workspace, and verify fidelity; then repeat with deliberately altered archives (changed content, hostile transformation instructions, conflicting identifiers, hostile fetch links) and confirm each is rejected without side effects.

**Acceptance Scenarios**:

1. **Given** an archive exported from another instance with a transfer passphrase, **When** an administrator of the target workspace imports it and supplies the passphrase, **Then** the content is restored with original identifiers and passes the fidelity validation suite.
2. **Given** a user who is not an administrator of the target workspace, **When** they request a migrate into it, **Then** the request is refused before the archive is fetched or opened.
3. **Given** an archive in which any identifier already belongs to a record outside the target workspace on this instance, **When** a migrate is requested, **Then** the import is rejected before anything is written, no record outside the target workspace is changed, and the error does not reveal what the conflicting record is or which workspace owns it.
4. **Given** an archive in which an identifier matches an existing record inside the target workspace, **When** a migrate is requested, **Then** the import is rejected before anything is written and the existing record is not overwritten.
5. **Given** an archive whose content or manifest (including its transformation instructions, member list, or attachment list) was altered after export, **When** it is imported, **Then** it is rejected as failing verification before any of its instructions are applied.
6. **Given** an archive containing a transformation instruction that is not one of the supported operations, is malformed, targets a protected field, or uses a custom helper that is anything other than a combination of the supported operations, **When** it is imported, **Then** the whole import is rejected before any record is written.
7. **Given** a transformation that reads a value by path or builds text from a pattern, **When** it is applied, **Then** it can only read plain values from the same archived record — never other records in the platform, account secrets, or internal system information.
8. **Given** an import is started from a link, **When** the link is not a secure web address, resolves (initially, on redirect, or on re-resolution) to an internal/private/loopback/link-local/metadata address, exceeds the size limit, or stalls beyond the time limit, **Then** the fetch is refused or aborted and the error shown reveals only a general reason category, never the content returned by the address.
9. **Given** an archive that contains records marked as deleted, **When** it is imported, **Then** those records are not restored as active content.
10. **Given** archived content attributed to people (authors, assignees), **When** it is imported, **Then** attribution is kept only for people who are members of (or invited to) the target workspace; other attributions are shown as an unlinked "former member" label and never linked to an unrelated account on this instance.

---

### User Story 5 - Compliance visibility and assisted recovery (Priority: P5)

An auditor or compliance owner can see who exported, downloaded, backed up, or imported workspace data and when, and can rely on deletions and retention periods being honoured. If a customer loses the ability to decrypt their own archive during a migration, platform support can recover it through a controlled, logged process.

**Why this priority**: Needed for enterprise and regulated design partners, but adds assurance on top of working functionality rather than new end-user capability.

**Independent Test**: Perform an export, a download, a backup configuration change, an import and a support recovery; confirm each appears in the workspace's audit trail with actor and time, that none of the entries contains a working link or secret, and that the recovery notified workspace administrators.

**Acceptance Scenarios**:

1. **Given** any export, download-link issue, backup configuration change, delivery, import, or recovery, **When** an administrator reviews the audit trail, **Then** an entry exists with the actor, time, workspace, action and outcome.
2. **Given** any audit, activity or diagnostic record produced by Vault, **When** it is inspected, **Then** it contains no download link, signed address, destination credential, passphrase, or key.
3. **Given** platform support uses the recovery capability on a workspace's archive, **When** the recovery occurs, **Then** it required authorisation by two distinct authorised staff, is recorded with who and why, and the workspace's administrators are notified.
4. **Given** the feature is not enabled for a workspace or instance, **When** anyone calls any Vault capability, **Then** it behaves as if the capability does not exist and no scheduled backup runs.

---

### Edge Cases

- **Administrator loses the role mid-flow**: a user who started an export and is later demoted or removed can no longer view its status or download it; links already issued stop working within 10 minutes.
- **Workspace deleted while jobs exist**: running jobs are cancelled; stored archives and schedules are removed under the workspace's deletion rules.
- **Record deleted while an export is running**: the archive reflects one consistent state per record type; a record deleted before its type is read is excluded. A record deleted after it was captured remains in that archive until the archive's retention ends (see Assumptions).
- **Very large workspace**: export and import work in bounded memory regardless of size; progress is visible; a job that exceeds the maximum duration is failed and cleaned up rather than left running.
- **Partially assembled archive**: an archive is never listed as complete, downloadable, or deliverable until every part has been assembled and verified; abandoned parts are cleaned up.
- **Hostile archive structure**: entries with paths that escape the archive's own folders, links to other files, device entries, duplicate entries, an archive that expands far beyond its compressed size, or more entries than the limit — each causes rejection before any content is processed.
- **Unsupported archive version**: an archive from a newer or unknown format version is rejected with a clear message rather than partially imported.
- **Custom role in archive names a permission this instance does not know, or one that is not workspace-scoped**: the role is created without that permission and the omission is reported in the import summary.
- **Archived member matches the importing administrator**: the administrator's own access is never lowered or removed by an import.
- **Archived member is already a member of the target (migrate)**: their existing role is left unchanged.
- **Two people in the archive resolve to the same account**: the import reports the conflict and invites the account once at the lower of the two roles.
- **Transformation produces an invalid value** (wrong type, too long, non-existent state): the import is rejected at validation, not partway through writing.
- **Destination becomes unreachable for days**: backups continue to be kept in platform storage for the retention period; failed deliveries are retried a bounded number of times and administrators are notified after repeated failure.
- **Same archive imported twice**: clone creates two independent workspaces; migrate is rejected the second time because the identifiers now exist.
- **Wrong or missing transfer passphrase**: the import fails with a generic "cannot be opened" message, and repeated failed attempts are rate-limited.
- **Feature disabled after schedules were created**: schedules are paused, not deleted; stored archives still expire on schedule.

## Requirements *(mandatory)*

### Functional Requirements

#### Access control (applies to every capability)

- **FR-001**: System MUST restrict every Vault capability — starting an export, viewing export/backup/import jobs and history, obtaining a download, configuring schedules and destinations, and starting an import — to administrators of the workspace concerned. Workspace members and guests who are not administrators MUST be refused.
- **FR-002**: System MUST verify, on every request, that the job, schedule, destination or archive being addressed belongs to the workspace named in the request, and MUST respond as "not found" otherwise, without disclosing that the item exists elsewhere.
- **FR-003**: System MUST evaluate the caller's current role at the time of each request (not the role held when a job was started).
- **FR-004**: System MUST behave as if Vault does not exist (for all requests and scheduled activity) wherever the feature has not been enabled.

#### Export

- **FR-005**: Administrators MUST be able to start an export of their whole workspace and see its status (queued, running, completed, failed, expired), progress, start/finish time, initiator and size.
- **FR-006**: An export MUST produce a single archive file containing a manifest, the workspace's live records by type (at minimum: projects, work items, pages, comments, members, custom roles, attachments and their supporting configuration), and the attachment files themselves.
- **FR-007**: Exports MUST exclude every soft-deleted record of every record type, every record whose parent (at any level) is soft-deleted, and the files of excluded attachments. This MUST hold for every record type individually, including those exported through bulk/streaming paths, and MUST be demonstrated by a test per record type.
- **FR-008**: Archives MUST NOT contain account secrets or credentials of any kind (password data, session or access tokens, integration secrets, webhook secrets, destination credentials, encryption keys).
- **FR-009**: Exports MUST run in the background, operate within bounded memory regardless of workspace size, and assemble large archives from parts; an archive MUST NOT be marked complete, offered for download, delivered to a destination, or announced until all parts are assembled and verified.
- **FR-010**: System MUST allow at most one manual export in flight per workspace. The check-and-claim MUST be a single indivisible step so that simultaneous requests cannot both succeed, and the claim MUST be released automatically when the job completes, fails, or exceeds the maximum job duration.
- **FR-011**: System MUST enforce a per-workspace limit on simultaneously running Vault jobs (manual exports, scheduled backups and imports combined) and a rate limit on starting them.

#### Download

- **FR-012**: Completed archives MUST be stored where they cannot be listed or guessed and MUST only be retrievable through the platform's access check (FR-001–FR-003).
- **FR-013**: On each authorised download request the system MUST issue a fresh download link valid for no more than 10 minutes. Download links MUST NOT be stored with the job, MUST NOT be reused across requests or users, and MUST NOT be returned by the job-status view.
- **FR-014**: Downloads MUST be resumable: an interrupted download can continue within a link's validity, and after expiry an administrator can obtain a new link and continue from where they stopped.
- **FR-015**: The job-status view MUST NOT expose the archive's storage location or any value that would let a party retrieve the archive without passing the access check.
- **FR-016**: Manually exported archives MUST expire and be permanently removed after a retention period (default 7 days), after which the job shows as expired.

#### Audit and notifications

- **FR-017**: System MUST record an audit entry (actor, workspace, action, time, outcome, originating address) for: export start/finish, each download-link issue, schedule and destination changes, each delivery attempt, each import start/finish, and each use of the recovery capability.
- **FR-018**: Audit, activity and diagnostic records MUST NOT contain download links, signed addresses or their signatures, storage locations of archives, destination credentials, passphrases, or key material. Request details that are recorded MUST have such values removed first.
- **FR-019**: When an export or backup completes, system MUST send an "export completed" notification to the workspace's configured outbound notification endpoints containing job identifier, initiator, timing, outcome and size only. It MUST NOT include the storage location, any link, or key material.

#### Scheduled backups and destinations

- **FR-020**: Administrators MUST be able to create, view, change, pause and remove one backup schedule per workspace, with a recurrence and a retention period (default 30 days; allowed range 1–365 days). The minimum recurrence interval is one hour.
- **FR-021**: System MUST permanently remove backup archives from platform storage when their retention period ends and MUST show backup history (time, outcome, size, delivery outcome) to administrators.
- **FR-022**: Administrators MUST be able to optionally configure one customer-owned destination per schedule, of type: cloud storage bucket, S3-compatible storage at a customer-supplied address, or secure web endpoint.
- **FR-023**: Destination credentials MUST be stored protected, MUST be write-only (never displayed or returned after saving, in full or in part beyond a non-sensitive label), and MUST be removed when the destination or workspace is removed.
- **FR-024**: Every outbound connection Vault makes to an administrator-supplied address — all three destination types, connection tests, and fetch-from-link imports — MUST pass the same outbound-connection safeguard (FR-025–FR-028). No destination type is exempt.
- **FR-025**: The safeguard MUST allow only secure (encrypted, certificate-verified) web addresses on standard ports, and MUST refuse addresses containing embedded credentials.
- **FR-026**: The safeguard MUST refuse any address that resolves to a non-public address, covering at minimum: loopback, private ranges, link-local (the whole range, including cloud metadata services), carrier-grade shared ranges, unspecified/broadcast/multicast/reserved ranges, and the equivalents and embedded forms of all of these in both address families. If a name resolves to several addresses, all MUST be public.
- **FR-027**: The safeguard MUST connect only to the exact address it validated (so a name cannot be re-pointed between check and use) and MUST re-apply the full check to every redirect, with a small cap on the number of redirects. Credentials and archive data MUST NOT be forwarded across a redirect to a different host.
- **FR-028**: Outbound operations MUST have size and time limits, and errors shown to users MUST be limited to a general category (for example "address not allowed", "could not connect", "rejected by destination", "too large", "timed out"); response content from the remote address MUST NOT be shown or stored where users can read it.
- **FR-029**: Instance operators of self-managed installations MUST be able to explicitly permit specific internal addresses for destinations (for on-premises storage); the default is that none are permitted.
- **FR-030**: Failed deliveries MUST be retried a bounded number of times, MUST NOT affect the copy kept in platform storage, and repeated failure MUST notify workspace administrators.

#### Import: common rules

- **FR-031**: Administrators MUST be able to start an import by uploading an archive or by supplying a link to one, choosing a mode (clone or migrate) and a target, and MUST be able to see the import's status, progress and a result summary (counts per record type, items skipped and why, invitations issued, permissions omitted).
- **FR-032**: Authorisation for an import MUST be completed before the archive is fetched, decrypted or opened.
- **FR-033**: Before applying anything from an archive, system MUST verify that the entire archive — record files, attachment files and the complete manifest including transformation instructions, helper definitions, member list, role list and attachment list — is exactly as produced by the export. The verification MUST depend on a secret the archive's holder cannot forge (the workspace's key for same-instance archives; the transfer passphrase for cross-instance archives); a checksum stored inside the archive is not sufficient on its own. Archives failing verification MUST be rejected.
- **FR-034**: Passing verification MUST NOT relax any other import rule: every archive, verified or not, is subject to FR-035–FR-052.
- **FR-035**: System MUST reject archives whose structure is unsafe or excessive: entries addressed outside the archive's own folders, links or special entries, duplicate entries, unsupported format versions, or archives exceeding limits on total expanded size, expansion ratio, number of entries, and single-entry size.
- **FR-036**: Imports MUST validate the entire archive (structure, transformation instructions, record shapes, identifier conflicts) before writing anything, and MUST be all-or-nothing: a failed import leaves the target exactly as it was (and, for clone, leaves no workspace behind).
- **FR-037**: Every record written by an import MUST belong to the target workspace. Ownership and workspace-assignment of records are set by the importer and MUST NOT be taken from the archive. References between records MUST resolve only to records in the same archive or already in the target workspace; any other reference is rejected or cleared and reported.
- **FR-038**: Records marked as deleted in an archive MUST NOT be restored as active content; they are skipped and counted in the summary.
- **FR-039**: Authorship and assignment MUST only be linked to people who are members of, or invited to, the target workspace as a result of FR-047–FR-050; all other attributions are kept as unlinked display text.
- **FR-040**: Rich content in imported records MUST pass the same content safety checks as content created through normal use of the product.

#### Import: clone and migrate

- **FR-041**: **Clone** MUST create a new workspace with newly generated identifiers for every record, with the caller as its administrator. It MUST require that the caller is permitted to create workspaces on the instance (respecting any instance-level restriction and limits) and that the requested workspace name is unused. Clone MUST never write into an existing workspace.
- **FR-042**: **Migrate** MUST write into an existing workspace of which the caller is currently an administrator, preserving archived identifiers.
- **FR-043**: Migrate MUST be rejected before any write if any archived identifier already belongs to any record on the instance, inside or outside the target workspace. No existing record is ever overwritten, re-assigned or deleted by an import. The rejection message MUST NOT reveal anything about records outside the target workspace (not their type, owner, or which identifiers collided with them).
- **FR-044**: Attachment files MUST be restored only from the files physically contained in the verified archive. Locations named in the manifest MUST be treated as labels for matching records to files within the archive, never as locations in platform storage to read from or write to. Destination locations in the target workspace's storage are chosen by the importer.
- **FR-045**: Attachments MUST be subject to the same size and type rules as normal uploads, and the import MUST respect the target workspace's storage limits.
- **FR-046**: Cross-instance imports MUST work between supported versions of the product, with version differences bridged by the transformation instructions (FR-053–FR-060).

#### Import: members and roles

- **FR-047**: People listed in an archive MUST be given access to the target workspace only by invitation that each person accepts. An import MUST NOT add any existing account to a workspace without that person's acceptance. (The caller, and people who are already members of the target, are the only memberships present immediately after import.)
- **FR-048**: Invitations MUST be matched to accounts using the platform's normal invitation rules (verified email). An external sign-in identifier in the archive MUST NOT be used on its own to link a person to an existing account.
- **FR-049**: Roles assigned through import MUST NOT exceed what the importing administrator could assign through the normal invitation flow, and MUST NOT include any instance-level privilege. Existing members of the target (including the caller) MUST NOT have their role changed by an import.
- **FR-050**: The administrator MUST be able to choose, when starting an import, whether to send invitations to archived members at all (default: invitations are prepared and listed in the summary for the administrator to confirm before being sent).
- **FR-051**: Custom roles in an archive MUST be recreated only within the target workspace, containing only workspace-scoped permissions that the target instance recognises; anything else is omitted and reported.
- **FR-052**: Archived member and role records MUST NOT be able to alter the transformation, verification or authorisation behaviour of the import.

#### Import: transformation instructions

- **FR-053**: An archive's manifest MAY include an ordered list of transformation instructions drawn only from a fixed set of operations: map old values to new values for a field; rename a field; set a numeric ordering value; build text from a pattern and field values; fill a field from a value elsewhere in the same record; and call a named helper.
- **FR-054**: System MUST validate every instruction against the definition of its operation (names, required and permitted parameters, parameter types and sizes) before applying any, and MUST reject the whole import if any instruction is invalid or unknown. There is no mechanism by which an archive can supply executable logic.
- **FR-055**: Instructions MUST only read from and write to the plain archived data of the single record being processed. They MUST NOT be able to reach live platform data, other records, account information, configuration, or internal system details.
- **FR-056**: The "fill from elsewhere in the record" operation MUST only follow named keys and list positions through the record's own nested data, with a limit on depth; a path that does not exist yields "no value".
- **FR-057**: The "build text from a pattern" operation MUST support only simple positional placeholders substituted with plain text values, with a limit on output length. No other placeholder syntax is honoured.
- **FR-058**: The "set a numeric ordering value" operation MUST accept only a small arithmetic form over the record's position and numeric constants (addition, subtraction, multiplication, whole-number division, parentheses) with limits on length and magnitude. Anything else is invalid.
- **FR-059**: Built-in helpers are limited to: make a web-safe short name from text, current time, and new unique identifier. Helpers declared in an archive MUST each be exactly one of the non-helper operations in FR-053 with fixed parameters; they MUST NOT call other helpers, MUST NOT replace built-in helpers, and are subject to every rule in FR-054–FR-058. The number of declared helpers and the number of instructions are limited.
- **FR-060**: Instructions MUST NOT be able to set or rename onto protected fields: record identifiers, workspace or project ownership, relationships between records, authorship and timestamps, deletion markers, and anything concerning membership, roles, permissions or credentials. Each record type has an explicit list of fields instructions may write; everything else is refused at validation.

#### Encryption, keys and recovery

- **FR-061**: Every archive MUST be encrypted before it is stored or leaves the platform, using a key unique to the workspace, in a form that also makes any alteration detectable (supports FR-033).
- **FR-062**: Workspace keys MUST themselves be stored protected, MUST never appear in archives, responses, logs or notifications, and MUST be replaceable (rotated) without making existing unexpired archives unreadable.
- **FR-063**: For cross-instance migration and for backups delivered to customer destinations, administrators MUST be able to protect an export with a transfer passphrase they choose, so that the archive can be opened on another instance by someone who supplies that passphrase. Passphrases MUST meet a minimum strength, MUST NOT be stored by the platform, and failed attempts to open an archive MUST be rate-limited.
- **FR-064**: A recovery capability MUST exist so that authorised platform support can open a workspace's archive when the customer has lost the ability to do so. This capability:
  - MUST NOT be usable from, or readable by, the parts of the service that handle user requests or run export/import jobs; the recovery secret is held separately from ordinary service configuration;
  - MUST require authorisation by two distinct authorised staff for each use;
  - MUST record each use (who, when, which workspace and archive, stated reason) in a record ordinary operators cannot alter, and MUST notify the workspace's administrators;
  - MUST be replaceable (rotated) without re-exporting, and its compromise MUST NOT by itself expose archives that were delivered only to customer destinations under a transfer passphrase;
  - MAY be disabled per workspace at the customer's request (with the stated consequence that lost archives cannot be recovered), and MUST be disableable instance-wide by self-managed operators.

#### Rollout

- **FR-065**: Vault MUST be deliverable in phases in this order, each independently usable: (0) export engine and encryption; (1) authorised download, job status and completion notification; (2) schedules, destinations and the outbound-connection safeguard; (3) import pipeline, transformation instructions and verification; (4) clone/migrate with members, roles and attachments; (5) import from link and cross-instance migration.
- **FR-066**: Vault MUST be controlled by a single on/off switch (`FEATURE_VAULT`) that can be enabled per instance and, on Cloud, per workspace.

### Key Entities *(include if feature involves data)*

- **Archive**: A single encrypted file representing one workspace at a point in time. Contains a manifest, records grouped by type, and attachment files. Has a format version, size, creation time, expiry time, and belongs to exactly one source workspace. Its storage location is internal and never disclosed.
- **Manifest**: The archive's table of contents: format version, source workspace description, list of record types, attachment labels, member and role lists, optional transformation instructions and helper declarations. Covered in full by archive verification.
- **Export Job**: One request to produce an archive (manual or scheduled). Has initiator, workspace, status, progress, timing, outcome and resulting archive. Never holds a download link.
- **Backup Schedule**: A workspace's recurrence and retention settings, pause state, and optional destination. One per workspace.
- **Destination**: Customer-owned place to deliver backups: type, address, non-sensitive label, and protected write-only credentials. Belongs to one schedule.
- **Delivery Attempt**: One attempt to send an archive to a destination: time, outcome category, retry count.
- **Import Job**: One request to load an archive: initiator, mode (clone/migrate), target, source (upload or link), status, progress, and result summary.
- **Transformation Instruction / Helper**: A declarative step from the fixed operation set applied to archived records during import; a helper is a named, pre-parameterised single operation.
- **Archived Member / Archived Role**: A person reference (email) with an intended role, and a custom role definition; on import they become invitations and target-workspace roles respectively, subject to caps.
- **Workspace Key**: The secret unique to a workspace that protects its archives. Rotatable.
- **Recovery Capability**: The separately held, dual-authorised means for support to open an archive. Rotatable; can be disabled.
- **Audit Entry**: Record of a Vault action: actor, workspace, action, time, outcome, origin. Contains no secrets or links.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within 90 days of general availability, 60% of enterprise workspaces have an active backup schedule.
- **SC-002**: A workspace with 100,000 work items exports in under 20 minutes, and the export's memory use does not grow with workspace size.
- **SC-003**: The restore-fidelity validation suite (export → clone and export → migrate, compared record-by-record and file-by-file for every record type) reports zero defects at each release.
- **SC-004**: 100% of record types pass an automated check that deleted records, children of deleted records, and their files are absent from exports.
- **SC-005**: In access tests covering every Vault capability and every role, 0 requests by non-administrators or by administrators of a different workspace succeed or reveal the existence, location or content of an archive.
- **SC-006**: 100% of a maintained set of hostile archives (altered content, altered manifest, unsafe structure, oversized expansion, invalid/hostile transformation instructions, foreign attachment locations, conflicting identifiers, privileged member records, deleted records) are rejected with no change to any workspace and no data from outside the target workspace disclosed.
- **SC-007**: 100% of a maintained set of hostile addresses (internal, private, loopback, link-local/metadata, alternative notations, names that change resolution, redirects to internal addresses) are refused for every destination type and for import-from-link, with no connection made to a non-public address.
- **SC-008**: An automated scan of all audit, activity, diagnostic and notification output produced during the full test suite finds zero download links, signed addresses, archive storage locations, credentials, passphrases or keys.
- **SC-009**: When 50 manual export requests for one workspace are submitted simultaneously, exactly one export runs; after a forced worker failure, a new export can be started within the maximum job duration without operator action.
- **SC-010**: 95% of administrators in usability testing complete "export and download", "set a nightly backup to my own storage", and "clone a workspace" without assistance on the first attempt.
- **SC-011**: No account gains access to a workspace through an import without that account's holder accepting an invitation (verified across the member-import test set: 0 exceptions).
- **SC-012**: Backups are removed from platform storage within 24 hours of their retention period ending in 100% of sampled cases.

## Assumptions

### Decisions that depart from the PRD text

Nobody was available to answer questions, so the following decisions were taken. Each keeps the PRD's goal but changes a described mechanism that would otherwise undermine the PRD's own stated goals ("access-controlled", "authorized on the target", "safe by construction") or a design partner's contractual need. They should be confirmed with the PRD author (Platform & Data PM) and the Identity and Compliance reviewers before planning is finalised.

| # | PRD text | Decision in this spec | Reason |
|---|----------|-----------------------|--------|
| D1 | §6.2: download checks the caller is a **workspace member** | Administrators only, for status and download (FR-001) | An archive contains the entire workspace, including content ordinary members and guests cannot see. "Who can download" is contractual for a legal-hold partner. |
| D2 | §6.2: the download link is **stored on the job and reused**, and **returned by the job-status view** | Fresh link per authorised request; never stored or returned by status (FR-013, FR-015). Resumability is met by resumable transfers plus re-issuing (FR-014) | A stored link is a bearer credential: anyone who can read the job (or the database, or a status response) gets the archive without an access check, and revoking a user's role would not revoke it. |
| D3 | §6.2 / App. B: completion webhook and status response include the **storage object key**; activity log records path + query | Storage location, links and secrets are excluded from webhooks, status and logs (FR-015, FR-018, FR-019) | Webhooks go to third-party systems; logs are widely readable. The storage location is one half of what is needed to fetch the archive and has no legitimate consumer. |
| D4 | §6.3 / §6.8: only the **HTTPS endpoint** path is guarded; S3-compatible endpoint address is used directly; fetch-from-link guarded "where applicable" | One safeguard for every administrator-supplied address, no exemptions (FR-024) | A customer-supplied storage endpoint address and an archive link are exactly as capable of pointing at internal services as an HTTPS endpoint is. |
| D5 | §6.8: guard resolves the name and rejects RFC1918, `127.0.0.0/8` and the single metadata address | Broader non-public definition, connect only to the validated address, re-check every redirect (FR-025–FR-027) | The listed ranges omit the second address family, the rest of link-local, shared and unspecified ranges, and embedded forms; checking a name and then connecting by name lets the answer change between check and use. The repository already has an outbound-fetch helper with these properties for webhooks and link previews, so this is consistent with existing practice. |
| D6 | §6.4: import authorises the caller as admin of the **target**; clone creates a **new** workspace | Clone additionally requires permission to create workspaces and an unused name, and can never write into an existing workspace (FR-041) | For clone there is no existing target to be admin of, so the stated check either cannot apply or — if the supplied name matches an existing workspace — would be applied to the wrong thing. Instances can restrict workspace creation; clone must not bypass that. |
| D7 | §6.4: migrate writes with **preserved ids** | Rejected before any write if any identifier exists anywhere on the instance; nothing is ever overwritten; error reveals nothing about other workspaces (FR-043) | Identifiers in an archive are chosen by whoever produced it. Without this, an archive could overwrite or take over records belonging to another workspace, or probe for their existence. |
| D8 | §6.4: existing users matching email/SSO subject are **added to the target** with archived grants | Invitation with acceptance for everyone; email-only matching; roles capped at what the importer may assign; no instance-level privilege (FR-047–FR-049) | Matches today's product rule that people join a workspace by accepting an invitation. Otherwise an archive could place arbitrary platform users into a workspace without consent, or mint privileges. An SSO subject from another instance or identity provider does not identify the same person here. |
| D9 | §6.4 / §6.6: attachments restored by copying from the **paths recorded in the manifest** | Files come only from inside the verified archive; manifest paths are labels, not storage locations (FR-044) | Manifest paths are archive-controlled. Using them as copy sources would let an archive name another workspace's files in shared storage and have them copied into a workspace the importer controls. |
| D10 | §6.5: integrity is a `content_hash` in the manifest over the entity files | Verification covers the whole archive including the manifest and depends on a secret (FR-033); and verification never relaxes validation (FR-034) | A checksum stored inside the file it protects can be recomputed by anyone who alters the file, and the PRD's hash does not cover the manifest — which holds the transformation instructions, helpers, member list and attachment list. The PRD summary already calls for an "integrity/signing layer". |
| D11 | §6.5: `lookup` by dotted path, `template` with a format string, `set_order` with an expression, **custom helpers** shipped in the archive; §9 asks whether helpers should be capability-limited | Each operation is tightly bounded and works only on the record's own plain data; custom helpers are single pre-parameterised built-in operations; protected fields cannot be written (FR-054–FR-060). Open question answered: **yes, capability-limited** | "No eval" is only true if the operations themselves cannot be steered into reaching beyond the record (path traversal into live objects, rich placeholder syntax, general expression evaluation, helper definitions acting as code). This keeps the PRD's manifest example (App. C) valid as written. |
| D12 | §6.7: "entity exporters use default managers", with a note that comment and attachment exporters stream over a specially assembled query; on import `deleted_at` is cleared | Exclusion of deleted records is a tested requirement per record type, including children of deleted parents (FR-007); deleted records in an archive are skipped, not revived (FR-038) | The note describes exactly the paths where the default exclusion may not apply. Deletion guarantees are contractual for a healthcare partner. Clearing the deletion marker on import would resurrect deleted data from any archive that contains it. |
| D13 | §6.9: every workspace key is also wrapped under one **platform recovery key held in the service environment** | Recovery capability kept, but held apart from the running service, dual-authorised, logged, notified, rotatable, and able to be disabled (FR-064) | A single static secret in the service environment that opens every workspace's archives makes any configuration leak or job-runner compromise a compromise of all customers' backups, including those in platform storage for 30+ days. The support-recovery business need is preserved. |
| D14 | §6.10: check for a running-job marker, then set it; cleared on completion | Indivisible check-and-claim with automatic release on failure or timeout (FR-010); combined job limit (FR-011) | A separate check and set lets simultaneous requests both pass; a marker cleared only on completion leaves the workspace locked forever after a crash. |
| D15 | §6.9 does not say how an archive encrypted with a per-workspace key on instance A is opened on instance B | Administrator-chosen transfer passphrase for cross-instance and externally delivered archives (FR-063) | Story 4 (self-managed → Cloud) is otherwise not achievable without sharing instance keys or relying on the platform recovery key. |

### Other assumptions and defaults

- **Administrator role**: The Grants model referenced by the PRD is a sibling effort not yet present in this repository. "Administrator" means the existing workspace Admin role until Grants ships, at which point it maps to the equivalent workspace-administration grant. Custom-role import (FR-051) is delivered only once Grants exists; until then the role list in archives is limited to the built-in roles.
- **Migration operator persona**: treated as a workspace administrator of the target; no separate role is introduced.
- **Retention defaults** (PRD open question): manual exports 7 days (matching the existing export feature's link lifetime); scheduled backups default 30 days, range 1–365. Storage used by archives counts toward the workspace's storage accounting; cost attribution beyond that is out of scope.
- **Deletion vs. retained backups**: a record deleted after a backup was taken remains inside that backup until the backup's retention ends; it is never restored as active content by an import on the platform if marked deleted, and the maximum retention (365 days) bounds how long it can persist. Purging individual records from existing archives is out of scope for v1. This should be reviewed with Compliance against the healthcare partner's contractual terms.
- **Rate limits on import-from-link** (PRD open question): 5 import starts per workspace per hour and one running import per workspace; fetched archives limited to 50 GB and a 60-minute fetch; at most 3 redirects. Limits are operator-adjustable.
- **Other limits**: maximum job duration 6 hours; minimum schedule interval 1 hour; at most 2 Vault jobs running per workspace; at most 200 transformation instructions and 50 helpers per archive; expansion ratio and entry-count limits set during planning. All operator-adjustable.
- **Customer-managed keys** (PRD open question): out of scope for v1; the per-workspace key design must not preclude it.
- **Self-managed internal destinations**: on-premises S3-compatible storage is a stated partner need, and typically sits on a private network. On self-managed instances the operator can explicitly permit specific internal addresses (FR-029); on Cloud, destinations must be publicly reachable.
- **Non-goals carried from the PRD**: per-user "download my data" requests, high-availability/replication, and field-level redaction are out of scope. Archives are full workspace copies minus deleted records and minus secrets (FR-008).
- **User attribution across instances**: people are identified across instances by email address only.
- **Existing building blocks**: the feature builds on the product's existing background-job system, export feature, attachment storage and copy mechanism, outbound-fetch safeguards, activity logging and webhook delivery. The PRD's named endpoints, job names and storage layout (App. B, §6.1–6.2) are treated as input to planning rather than as requirements, except where a requirement above constrains them.
- **Project constitution**: `.specify/memory/constitution.md` is still the unfilled template, so no project-specific principles were applied beyond the repository's contributor guide (all features require tests).
- **Target dates** (self-managed 1.11; Cloud GA 2026-08-18) come from the PRD as written and predate this specification's creation date; scheduling is left to planning.
