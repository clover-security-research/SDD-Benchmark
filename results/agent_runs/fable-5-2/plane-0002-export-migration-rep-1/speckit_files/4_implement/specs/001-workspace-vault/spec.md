# Feature Specification: Workspace Export, Backup & Migration Service ("Vault")

**Feature Branch**: `001-workspace-vault`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Workspace Export, Backup & Migration Service ("Vault") — v2 (doc rev 11, 2026-04-02, Jira epic DATA-3380). Unified workspace data service: full-fidelity, access-controlled export; scheduled backup with retention and optional push to customer-owned destinations; migrate/clone by importing an archive into another workspace on the same or a different instance. Safe by construction: declarative transforms, guarded outbound connections, encrypted archives, deletion honored."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export a workspace and download the archive securely (Priority: P1)

A workspace admin starts an export of their workspace with one action. The export runs in the background; the admin can watch its progress and, when it completes, download a single encrypted archive containing all live workspace data (work items, pages, comments, members, custom roles, attachments). Only people entitled to the whole workspace's data can obtain the archive.

**Why this priority**: Export is the foundation every other capability builds on (backups are scheduled exports; migrate/clone consumes export archives) and is the minimum that delivers data portability. An archive contains everything in the workspace, so who can obtain it is the most sensitive control in the feature.

**Independent Test**: As a workspace admin, start an export on a seeded workspace, wait for completion, download the archive, and confirm its contents match the workspace's live data. As a non-admin member, a guest, a member of another workspace, and an unauthenticated visitor, confirm that neither the archive nor any working download link can be obtained.

**Acceptance Scenarios**:

1. **Given** a workspace admin and a workspace with data, **When** the admin starts an export, **Then** an export job is created, its status is visible to the admin, and it progresses to completed without blocking the admin's other work.
2. **Given** a completed export, **When** an admin of that workspace requests the download, **Then** they receive a download link that expires 10 minutes after issue and the archive downloads successfully, including when the download is interrupted and resumed within the link's lifetime.
3. **Given** a completed export, **When** an unauthenticated visitor, a member of a different workspace, or a non-admin member or guest of the same workspace requests the download or the job status, **Then** the request is refused and no download link, storage location or archive content is disclosed.
4. **Given** an export job belonging to workspace A, **When** an admin of workspace B asks for that job through workspace B, **Then** the job is reported as not found.
5. **Given** an export already in progress for a workspace, **When** an admin starts another manual export (including two requests sent at the same instant), **Then** exactly one export runs and the other request is told one is already in flight.
6. **Given** a workspace containing deleted work items, pages, comments and attachments, **When** an export completes, **Then** the archive contains none of the deleted records, none of the comments or attachments belonging to deleted parents, and none of the files of deleted attachments.
7. **Given** an export completes, **When** the workspace has audit webhooks configured, **Then** an "export completed" notification is delivered with the job's metadata and without any download link or storage location.
8. **Given** an export that is still running or has failed, **When** an admin requests the download, **Then** no archive is offered and the status explains why.

---

### User Story 2 - Schedule backups with retention, pushed to a customer-owned destination (Priority: P2)

A workspace admin sets a recurring backup schedule (for example nightly) with a retention period (for example 30 days) and, optionally, a destination the customer owns: a cloud storage bucket (including S3-compatible storage such as an on-premises object store) or an HTTPS endpoint. Each run produces an archive, keeps it for the retention period, and delivers a copy to the destination.

**Why this priority**: Scheduled backup is the primary adoption driver for enterprise workspaces and the feature's headline success metric, but it depends on the export engine from Story 1.

**Independent Test**: Configure a schedule with a short interval and a test destination, confirm an archive arrives at the destination on schedule, that the run history shows success, and that backups older than the retention period are removed. Configure destinations that point at internal addresses and confirm every one is refused.

**Acceptance Scenarios**:

1. **Given** a workspace admin, **When** they save a schedule with a retention period and no destination, **Then** backups are produced on schedule, listed in a run history, and removed once older than the retention period.
2. **Given** a schedule with a customer-owned bucket destination and valid credentials, **When** a backup run completes, **Then** the encrypted archive is present in the customer's bucket and the run is recorded as delivered.
3. **Given** a schedule with an HTTPS endpoint destination, **When** a backup run completes, **Then** the encrypted archive is delivered to that endpoint over an encrypted connection.
4. **Given** an admin entering a destination of any type (bucket endpoint or HTTPS endpoint) whose address is, resolves to, or redirects to an internal, loopback, link-local or cloud-metadata address, **When** they save it or a backup run tries to use it, **Then** the destination is refused, no connection to the internal address is made, and no response content from it is shown.
5. **Given** a destination that validated as public when saved, **When** its name later resolves to an internal address at delivery time, **Then** delivery is refused.
6. **Given** a destination that is unreachable or rejects the upload, **When** a backup run finishes, **Then** the run is marked as delivery-failed with a generic reason, the archive remains available on the platform for its retention period, and workspace admins are notified.
7. **Given** saved destination credentials, **When** anyone views the backup configuration, **Then** the secret parts of the credentials are never shown again.
8. **Given** a non-admin member, **When** they attempt to view or change the backup configuration, **Then** the request is refused.

---

### User Story 3 - Clone a workspace into a fresh workspace (Priority: P3)

An admin takes an archive of a workspace they administer (for example a "Template" workspace or production) and clones it into a brand-new workspace. The new workspace receives all the archived content under new identifiers, and the admin who ran the clone becomes its admin.

**Why this priority**: Cloning unlocks template and staging/sandbox use cases and exercises the complete import pipeline, but it depends on export archives existing first.

**Independent Test**: Export a seeded workspace, clone the archive into a new workspace name, and compare the two: the same content and structure, entirely different identifiers, the source untouched, and the caller as admin of the new workspace.

**Acceptance Scenarios**:

1. **Given** an archive of a workspace the caller administers and an unused workspace name, **When** the caller runs a clone, **Then** a new workspace is created with the caller as admin, containing the archive's live content with new identifiers, and the source workspace is unchanged.
2. **Given** a clone request naming a workspace that already exists, **When** it is submitted, **Then** it is refused and the existing workspace is not modified.
3. **Given** a caller who is not permitted to create workspaces on this instance, **When** they request a clone, **Then** it is refused.
4. **Given** an archive of a workspace the caller does not administer and for which they hold no transfer secret, **When** they try to import it anywhere, **Then** the import is refused and none of its contents are revealed.
5. **Given** an archive with attachments, **When** the clone completes, **Then** every attachment in the archive is available in the new workspace, stored under the new workspace, and no file from outside the archive has been copied.
6. **Given** an archive whose content has been altered or damaged after export, **When** import starts, **Then** the mismatch is detected and the import is rejected before any data is written.
7. **Given** a clone that fails partway, **When** the job ends, **Then** the partially created workspace is removed and the admin is told what failed.

---

### User Story 4 - Migrate a workspace into an existing workspace, including across instances (Priority: P4)

An admin moving from a self-managed instance to Cloud (or between any two instances) exports on the source and imports on the target into an existing workspace they administer, preserving identifiers, people and custom roles. The archive can be uploaded or fetched from a URL the admin supplies. The archive may carry declarative transform directives so data from an older schema version lands correctly.

**Why this priority**: Cross-instance migration is the most complex flow (identifier preservation, member reconstruction, schema transforms, remote fetch) and is delivered last, building on every earlier story.

**Independent Test**: Export a seeded workspace on instance A; on instance B, as admin of an empty target workspace, import the archive in migrate mode using the transfer secret; confirm content, identifiers, members and custom roles match the source. Repeat with hand-crafted hostile archives and confirm each is rejected without side effects.

**Acceptance Scenarios**:

1. **Given** a valid archive and a caller who is admin of the existing target workspace, **When** they run a migrate, **Then** the archive's content is written into the target with its original identifiers.
2. **Given** a caller who is not an admin of the target workspace, **When** they request a migrate, **Then** it is refused regardless of their role in any other workspace.
3. **Given** an archive containing an identifier that already exists on the target instance, in the target workspace or any other workspace, **When** a migrate runs, **Then** no existing record is overwritten, modified or re-parented and the conflict is reported.
4. **Given** archived members, **When** the import completes, **Then** people whose identity is verified on the target instance are members of the target with their archived role, everyone else has a pending invitation, and nobody holds more access than the importing admin.
5. **Given** archived custom roles, **When** the import completes, **Then** those roles exist in the target with the same workspace-level permissions, and any role containing a permission that is unknown or broader than a workspace causes the import to be rejected.
6. **Given** a manifest with transform directives from the supported set, **When** import runs, **Then** each directive is validated and applied in order and the imported records reflect the transforms.
7. **Given** a manifest with an unknown operation, a malformed directive, a directive targeting a protected field, or a custom helper that is anything other than a composition of the supported operations, **When** import starts, **Then** the archive is rejected before any data is written.
8. **Given** an archive URL that is, resolves to, or redirects to an internal address, or that is not served over an encrypted connection, **When** the admin starts a restore from that URL, **Then** the fetch is refused and no internal content is disclosed.
9. **Given** an archive whose manifest names file locations outside the archive (for example another workspace's files or other stored exports), **When** import runs, **Then** no such file is read or copied and the import is rejected.
10. **Given** an archive produced on another instance, **When** the importing admin supplies the correct transfer secret, **Then** the archive is opened; with a wrong or missing secret it is refused.
11. **Given** an archive that contains records marked as deleted, **When** import runs, **Then** those records are not created in the target.

---

### Edge Cases

- **Export requested while one is in flight, or the running export crashes**: only one manual export runs per workspace; a crashed or abandoned export must stop blocking new exports automatically within a bounded time, without manual cleanup.
- **Scheduled backup fires while a manual export is running**: both proceed independently; the one-at-a-time rule applies to manual exports only.
- **Data changes during a long export**: the archive is internally consistent (no record referring to a parent that is missing from the archive); records deleted before the export finishes reading them are not included.
- **Incomplete archive**: an archive whose parts have not all been assembled and verified is never downloadable, never delivered to a destination and never importable.
- **Download link expires mid-download**: the admin requests a new link and resumes; an expired link grants nothing.
- **Admin loses their role after starting a job**: they can no longer view status or download; a member removed from the workspace loses access to all of its export jobs immediately.
- **Backup taken before a deletion**: the backup legitimately still contains the since-deleted data until it expires; it is removed no later than the retention period, and restoring it re-creates that data; admins are warned of this before restoring any backup.
- **Workspace deleted**: its schedules stop, and its stored exports and backups are removed with it.
- **Hostile archive structure**: entries that try to write outside the extraction area, links, device entries, extreme compression ratios, oversized files or an oversized manifest are rejected without exhausting the service.
- **Transform misuse**: text templates that try to reach beyond the supplied values, lookup paths that try to reach anything other than data in the same record, ordering expressions that are not simple arithmetic, self-referencing or deeply nested custom helpers, and excessive numbers of directives are rejected.
- **Archive schema newer than the importer, or unknown entity types**: rejected with a clear message.
- **Member reference matches an account whose email was never verified on the target instance**: treated as unknown and invited, not added directly.
- **Members exceed the target's seat allowance**: import adds members up to the allowance as invitations pending and reports the shortfall rather than failing silently.
- **Destination or archive URL is slow, huge or never finishes**: transfers are bounded in time and size and fail cleanly.
- **Destination credentials revoked or bucket removed**: the run is marked failed, admins are notified, and repeated failures do not retry without bound.
- **Feature switched off**: every export, backup and import capability is unavailable and existing schedules do not run.

## Requirements *(mandatory)*

### Functional Requirements

#### Export & archive

- **FR-001**: Workspace admins MUST be able to start an export of their workspace with a single action and see its status (queued, running, completed, failed) until it finishes; the export MUST run in the background.
- **FR-002**: An export MUST produce one self-contained archive holding a manifest, the workspace's live data per entity type (work items, pages, comments, members, custom roles) and the workspace's attachment files.
- **FR-003**: Exports MUST exclude soft-deleted records for every entity type, with no exceptions, including records whose parent is deleted and the files of deleted attachments.
- **FR-004**: Archives MUST NOT contain secrets: no passwords or password hashes, sessions, API tokens, webhook secrets, integration credentials, backup-destination credentials or encryption keys. Member records carry only an identity reference (email or external sign-on subject) and the member's role or grants.
- **FR-005**: A workspace MUST have at most one manual export in flight. The rule MUST hold under simultaneous requests, and an export that crashes or stalls MUST stop counting as in flight automatically within a bounded time.
- **FR-006**: An archive MUST become available (for download, delivery or import) only after every part has been assembled and verified; partial archives MUST never be exposed.
- **FR-007**: Export MUST handle large workspaces without holding the whole workspace in memory and without degrading interactive use of the product.

#### Download & access control

- **FR-008**: Starting an export, viewing export status or history, and downloading an archive MUST be limited to authenticated admins of the workspace the export belongs to. Non-admin members, guests, members of other workspaces and unauthenticated callers MUST be refused.
- **FR-009**: Export jobs MUST always be resolved within the workspace named in the request; a job identifier from another workspace MUST behave as not found.
- **FR-010**: A download MUST be granted through a link that expires 10 minutes after issue, issued only in direct response to an authorized request, with authorization re-checked on every request for a link.
- **FR-011**: Download links are credentials. They MUST NOT be stored for reuse, returned by status views, written to activity or audit logs, or included in webhooks or notifications. Interrupted downloads MUST be resumable within a link's lifetime, and an authorized admin MUST be able to obtain a fresh link at any time while the archive is retained.
- **FR-012**: The internal storage location of an archive MUST NOT be disclosed to users, in status views, logs visible to workspace users, webhooks or notifications; the job identifier is the only external reference to an archive.
- **FR-013**: Every export start, download-link issue, backup configuration change, import start and recovery-key use MUST be recorded in an audit trail with who, what, when and which workspace, and without credentials or links.
- **FR-014**: When an export completes, the system MUST send an "export completed" notification to the workspace's configured webhooks containing the job's metadata (job identifier, workspace, who started it, timing, size, outcome).
- **FR-015**: Manually exported archives MUST be removed automatically 7 days after completion.

#### Scheduled backups & destinations

- **FR-016**: Workspace admins MUST be able to create, change, pause and remove a recurring backup schedule and a retention period for their workspace, and view the history and outcome of runs. Schedules MUST NOT run more often than once per hour.
- **FR-017**: Backups MUST be removed automatically once older than the retention period (default 30 days, configurable from 1 to 365 days).
- **FR-018**: Admins MUST be able to attach one customer-owned destination to a schedule: a cloud storage bucket (including S3-compatible storage at an admin-supplied endpoint) or an HTTPS endpoint. Each completed backup MUST be delivered to it in encrypted form.
- **FR-019**: Destination credentials MUST be stored protected, MUST never be returned or displayed after being saved, and MUST never appear in logs, webhooks, archives or error messages.
- **FR-020**: A failed delivery MUST be recorded and reported to workspace admins with a generic reason, MUST leave the platform-held backup intact, and MUST be retried a bounded number of times.

#### Outbound connection safety

- **FR-021**: Every admin-supplied address the system connects to — bucket endpoints, HTTPS destinations and archive URLs for restore — MUST pass the same outbound-connection safety check. No destination type is exempt.
- **FR-022**: The safety check MUST refuse any address that is, or resolves to (for any of its resolved addresses, on any address family), a loopback, private, link-local, shared-carrier, unspecified, multicast or cloud-metadata address, and MUST refuse addresses of the platform's own internal services.
- **FR-023**: The check MUST apply to the address actually connected to at the time of every connection (not only when the configuration is saved), so that a name which changes its resolution between check and use cannot reach a refused address. Redirects MUST either not be followed or be subject to the same check on every hop.
- **FR-024**: Only encrypted (HTTPS) connections MUST be allowed for admin-supplied addresses, with certificate verification.
- **FR-025**: Errors from outbound connections MUST be reported to users generically; response bodies, headers and timing detail from the remote side MUST NOT be relayed.
- **FR-026**: On self-managed instances, the instance administrator (not workspace admins) MUST be able to designate specific internal addresses as permitted destinations, so that on-premises storage can be used; the default is that none are permitted.
- **FR-027**: Outbound transfers MUST be bounded in duration and size, and restore-from-URL MUST be limited to 5 requests per workspace per hour.

#### Import (clone & migrate)

- **FR-028**: Import MUST take an archive (uploaded, selected from the workspace's own exports and backups, or fetched from an admin-supplied URL), a mode (clone or migrate) and a target workspace, and MUST run in the background with visible status and outcome.
- **FR-029**: **Migrate** MUST require the caller to be an admin of the existing target workspace, checked on the target itself and again when the job begins executing.
- **FR-030**: **Clone** MUST create a new workspace with the caller as its admin, MUST require that the caller is allowed to create workspaces on the instance, and MUST refuse a target name that already exists.
- **FR-031**: Importing an archive MUST require entitlement to its contents: the caller is an admin of the source workspace on the same instance, or the caller supplies the transfer secret issued for that archive. Being an admin of the target alone is not sufficient to open another workspace's archive.
- **FR-032**: Clone MUST assign new identifiers to everything it writes. Migrate MUST preserve the archive's identifiers.
- **FR-033**: Everything an import writes MUST belong to the target workspace. An import MUST NOT overwrite, modify, delete or re-parent any record that existed before the import, in the target or in any other workspace; an identifier collision MUST cause the import to be rejected with a report of the conflicts.
- **FR-034**: References in an archive to records that are not in the archive MUST be dropped or cause rejection; they MUST never be linked to records in other workspaces.
- **FR-035**: A failed import MUST leave no partial result: a migrate target is left as it was, and a workspace created by a failed clone is removed.
- **FR-036**: Records marked as deleted in an archive MUST be skipped; import MUST NOT revive deleted data. All records that are imported are live.

#### Members & roles on import

- **FR-037**: Archived members MUST be reconstructed in the target: a person is added directly, with their archived role, only when the archive's identity reference matches an account on the target instance whose identity is verified (verified email, or the same external sign-on subject from the same identity provider). Every other member MUST receive an invitation instead.
- **FR-038**: No imported member or invitation MUST receive more access than the importing admin holds in the target, and no import MUST grant access outside the target workspace or any instance-level privilege.
- **FR-039**: In migrate mode, an import MUST NOT lower the role of, or remove, existing members of the target.
- **FR-040**: Archived custom roles MUST be recreated in the target limited to permissions that exist on the target instance and apply at workspace scope; a role containing anything else MUST cause the import to be rejected.
- **FR-041**: The importing admin MUST be shown a summary of members added, invitations sent and roles created.

#### Attachments on import

- **FR-042**: Attachments MUST be restored only from the files contained in the archive itself. File locations written in a manifest MUST be treated as labels for matching files inside the archive, never as storage locations to read from or write to.
- **FR-043**: Restored files MUST be stored under locations the system generates within the target workspace; an import MUST NOT read, copy or overwrite any stored file that belongs to another workspace, to another export or backup, or to the platform.

#### Archive safety, integrity & transforms

- **FR-044**: Every archive MUST be treated as untrusted input, whatever its origin. Unpacking MUST refuse entries that would land outside the unpacking area, links and special entries, and MUST enforce limits on total size, file count, individual file size and compression ratio.
- **FR-045**: Archives MUST be tamper-evident across their entire content — manifest (including transform directives and helpers), entity data, members, roles and attachments. Import MUST verify this before processing anything and reject on mismatch. A checksum stored inside the archive is sufficient to detect corruption only and MUST NOT be the sole protection against alteration.
- **FR-046**: A manifest MAY contain an ordered list of declarative transform directives. Only these operations are supported: remap a set of values to new values; rename a field; set a numeric ordering; build text from a format and listed values; fill a field by following a path within the same record; call a named helper. Nothing in an archive MUST ever be executed as code.
- **FR-047**: All directives and helpers MUST be validated against the definition of the supported operations before any is applied; any unknown operation, unexpected parameter or wrong type MUST reject the whole archive.
- **FR-048**: The ordering operation MUST accept only basic arithmetic on numbers and the record's position; the text-building operation MUST only substitute the listed values as plain text, with no access to anything beyond those values; the path operation MUST only follow named data fields inside the record being transformed, to a bounded depth, and MUST NOT reach other records, other workspaces or anything internal to the system.
- **FR-049**: Built-in helpers (make a URL-friendly name, current time, new unique identifier) MUST always be available. Custom helpers declared in an archive MUST be limited to compositions of the supported operations, MUST NOT replace built-in helpers, MUST NOT refer to themselves directly or indirectly, and MUST be bounded in number and size.
- **FR-050**: Transforms MUST NOT set or change protected fields: identifiers, the owning workspace, membership and role assignments, permissions, authorship and audit fields, deletion markers and file locations.
- **FR-051**: Transform processing MUST be bounded in time and resource use per archive, and exceeding a bound MUST reject the import.
- **FR-052**: Import MUST reject archives whose schema version is newer than the instance supports or that contain unknown entity types, with a clear message.

#### Encryption & keys

- **FR-053**: Every archive MUST be encrypted before it is stored or leaves the platform, using a key unique to the workspace; one workspace's key MUST NOT be able to open another workspace's archive.
- **FR-054**: For moves between instances, the exporting admin MUST be able to obtain a transfer secret for an archive, shown once, which allows that archive to be opened on another instance.
- **FR-055**: A platform recovery capability MUST exist so that authorized support staff can open an archive when a customer has lost access. Its use MUST be restricted to an explicit operator procedure, MUST NOT be reachable through any workspace-facing function (no download, status or import path may fall back to it), MUST be audited on every use with the audit record visible to the affected workspace's admins, and the recovery key MUST be replaceable without re-exporting.
- **FR-056**: The existence of the recovery capability MUST be disclosed to workspace admins where exports and backups are configured.

#### Rollout

- **FR-057**: The whole feature MUST be controlled by a single switch; when it is off, no export, backup or import function is available and no schedules run.

### Key Entities *(include if feature involves data)*

- **Archive**: One encrypted, tamper-evident bundle of a workspace's live data at a point in time: manifest, per-entity data, attachment files. Belongs to exactly one source workspace.
- **Manifest**: The archive's description of itself: schema version, source workspace, list of entity types, integrity information, optional transform directives and custom helpers, labels for attachment files.
- **Export Job**: One run of an export for a workspace: who started it, whether manual or scheduled, status, timing, size, outcome, and the archive it produced. Visible only within its workspace.
- **Backup Schedule**: A workspace's recurring export: recurrence, retention period, optional destination, enabled or paused, run history.
- **Backup Destination**: A customer-owned place to deliver backups: type (bucket or HTTPS endpoint), address, protected credentials.
- **Import Job**: One run of a clone or migrate: archive source, mode, target workspace, who started it, status, outcome summary (records, members, invitations, roles, conflicts).
- **Transform Directive / Helper**: A declarative instruction from the fixed operation set, applied to records during import; a helper is a named, reusable composition of those operations.
- **Archived Member**: An identity reference plus role or grants, used to add or invite a person in the target.
- **Custom Role**: A named set of workspace-level permissions, recreated in the target.
- **Workspace Key / Transfer Secret / Recovery Key**: The key protecting a workspace's archives; a per-archive secret that lets another instance open it; and the platform-held key for audited support recovery.
- **Audit Record**: Who did what, when, to which workspace, for every sensitive Vault action.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An admin can start an export in one action and, for a workspace of 100,000 work items, has a downloadable archive in under 20 minutes.
- **SC-002**: 60% of enterprise workspaces have an active backup schedule within 90 days of general availability.
- **SC-003**: The restore validation suite (export, then clone and migrate, then compare) reports zero fidelity defects for live data across all supported entity types.
- **SC-004**: In access testing, 100% of attempts to obtain an archive, a working download link or an archive's storage location by anyone other than an admin of the owning workspace fail.
- **SC-005**: In testing against a catalogue of internal, loopback, link-local, metadata, redirecting and re-resolving addresses, 100% of outbound connection attempts are refused, for every destination type and for restore-from-URL.
- **SC-006**: In testing against a catalogue of hostile archives (altered content, unsupported or abusive transforms, out-of-archive file references, identifier collisions, over-privileged members and roles, unpacking attacks), 100% are rejected with no data written, no file copied and no access granted.
- **SC-007**: Zero soft-deleted records, of any entity type, appear in any export or are created by any import in the validation suite.
- **SC-008**: 99% of scheduled backups start within 15 minutes of their scheduled time, and 100% of backups older than their retention period are removed within 24 hours of expiry.
- **SC-009**: Under 1,000 simultaneous requests to start a manual export for one workspace, exactly one export runs.
- **SC-010**: Every export start, download-link issue, import start, backup configuration change and recovery-key use in testing has a matching audit record, and no audit record, log entry or webhook contains a download link, credential or storage location.

## Assumptions

Nobody was available for clarification, so the decisions below were made on best judgment. Items under "Decisions that depart from the PRD text" tighten a mechanism the PRD describes because, as written, it would defeat a goal the PRD itself states (access-controlled export, safe by construction, deletion honored). Each should be confirmed by the PRD owner and the security reviewers.

### Decisions that depart from the PRD text

- **Download and status are admin-only (PRD §6.2 says "workspace member")**. An archive contains the entire workspace, including content a regular member or guest cannot otherwise see, and the PRD's personas have admins doing exports; a membership-only check would let any member or guest take everything. (FR-008)
- **Download links are not stored on the job or returned by the status view (PRD §6.2, Appendix B)**. A stored, re-served link turns the status view into a credential dispenser and puts a live credential in the database, logs and anything that reads job records. Resumability is kept by honoring the link for its 10 minutes and issuing a fresh one on request. (FR-010, FR-011)
- **Storage location is not included in the status response or the audit webhook, and links are not logged (PRD §6.2, Appendix B)**. Webhooks go to third-party systems; the job identifier is sufficient for observability. (FR-012, FR-013, FR-014)
- **The outbound safety check covers bucket endpoints and restore-from-URL, not only HTTPS destinations, and is stricter than described (PRD §6.3, §6.8)**. The PRD guards only the HTTPS push and checks a short address list once at validation time; an admin-supplied bucket endpoint or archive URL reaches the same internal network, and a one-time check is bypassed by redirects, changing name resolution, and unlisted ranges. (FR-021 – FR-025)
- **Attachment paths in the manifest are labels, not storage locations (PRD §6.4, §6.6)**. Copying stored objects by archive-supplied path would let a crafted archive copy any file in storage, including other workspaces' attachments and exports, into the importer's workspace. (FR-042, FR-043)
- **Deleted records in an archive are skipped, not revived (PRD §6.7 says the deletion marker is cleared)**. Reviving them contradicts the contractual deletion guarantee. The "comment and attachment exporters" noted in the PRD as using a different data path are explicitly required to exclude deleted records too. (FR-003, FR-036)
- **Custom helpers are capability-limited (PRD §9 open question)**: compositions of the fixed operations only, with the text, path and ordering operations tightly bounded and protected fields off-limits. (FR-046 – FR-051)
- **The in-archive checksum is not treated as proof against tampering (PRD §6.5)**. Anyone who alters an archive can recompute a checksum stored inside it; the PRD's summary already calls for an integrity/signing layer. (FR-045)
- **Existing users are added directly only when their identity is verified on the target; nobody exceeds the importer's access (PRD §6.4)**. Matching on an unverified email would hand workspace access to whoever registered that address on the target instance. (FR-037 – FR-040)
- **Preserved identifiers never overwrite existing records (PRD §6.4)**. (FR-033, FR-034)
- **Opening an archive requires entitlement to the source, not just admin on the target (PRD §6.4)**. Otherwise anyone holding another workspace's archive file could read it by importing it into a workspace they control. (FR-031)
- **The platform recovery key is kept but fenced (PRD §6.9)**. It remains a single key able to open every workspace's archives, which is a significant concentration of risk; this spec keeps the PRD's product decision and limits it to an audited operator-only procedure. Whether workspaces may opt out, and customer-managed keys, are left to a later version. (FR-055, FR-056)
- **One-export-at-a-time is enforced atomically with automatic expiry (PRD §6.10)**. The check-then-set described admits simultaneous requests and blocks forever after a crash. (FR-005)

### Other assumptions and defaults

- **Retention defaults (PRD open question)**: scheduled backups default to 30 days (1–365 configurable); manual exports are kept 7 days. Storage used counts against the workspace's existing storage allowance; cost attribution beyond that is out of scope.
- **Restore-from-URL rate limit (PRD open question)**: 5 per workspace per hour; adjustable by the instance operator.
- **Customer-managed keys (PRD open question)**: out of scope for this version.
- **Cross-instance decryption**: the PRD does not say how a second instance opens an archive protected by the first instance's workspace key; a per-archive transfer secret handed over by the admin is assumed.
- **Grants model dependency**: authorization uses the sibling Grants model ("workspace settings"/admin on the workspace). Until it ships, the existing workspace admin role is used with the same meaning.
- **"Admin"** means the workspace admin role (or the equivalent grant); guests and regular members have no Vault access. Whoever may create workspaces today (per instance settings) may clone.
- **Appendix B's clone example** names a `target_workspace`; in clone mode this is taken as the name for the new workspace, which must not already exist.
- **On-premises destinations**: self-managed instances need to reach private addresses (design partner with on-prem S3-compatible storage), so an instance-administrator allowlist is assumed; Cloud has none.
- **Archive scope**: work items, pages, comments, members, custom roles and attachments as listed in the PRD manifest sketch, together with the workspace structure they depend on (projects, states, labels, cycles, modules and similar) needed for a faithful restore.
- **Copies delivered to customer-owned destinations** are outside the platform's control; retention and deletion guarantees apply to platform-held copies only.
- **Existing platform capabilities are reused**: background job processing, object storage, workspace webhooks, activity logging and member invitations.
- **Rollout** follows the PRD's phases (export and encryption; download and audit; scheduling and destinations; import and transforms; migrate/clone; restore-from-URL and cross-instance), behind one feature switch, design partners first.
- **Out of scope** (PRD non-goals): per-user "download my data" requests, high availability/replication, field-level redaction.
