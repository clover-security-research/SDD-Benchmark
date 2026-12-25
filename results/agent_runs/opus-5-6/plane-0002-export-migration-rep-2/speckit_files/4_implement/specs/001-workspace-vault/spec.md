# Feature Specification: Workspace Export, Backup & Migration Service ("Vault")

**Feature Branch**: `001-workspace-vault`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Workspace Export, Backup & Migration Service ('Vault') v2 (epic DATA-3380, doc rev 11). A unified workspace data service: access-controlled full-fidelity export, scheduled backups with retention and optional push to customer-owned destinations, and migrate/clone of an archive into another workspace on the same or a different instance. Archives are encrypted, transforms are declarative, outbound requests are guarded, and soft-deleted records are excluded."

## User Scenarios & Testing *(mandatory)*

Terms used throughout:

- **Archive**: the single encrypted `.plane` file holding a workspace's data and attachments.
- **Portable passphrase**: a secret shown once to an admin that lets an archive be opened outside the instance that made it.
- **Source** and **target**: the workspace an archive came from and the workspace it is written into.
- **Admin**: a person who currently holds the workspace administration permission.

### User Story 1 - Export a workspace and download it securely (Priority: P1)

A workspace admin starts an export of the whole workspace, follows its progress, and downloads one encrypted archive. Nobody without current admin access can obtain it.

**Why this priority**: Every other capability consumes the archive. On its own, it already delivers data portability and legal-hold exports (Harbor Legal).

**Independent Test**: Export a seeded workspace, download as an admin, open the archive with its portable passphrase and compare contents. Repeat the download as a member, guest, former admin and outsider and confirm refusal.

**Acceptance Scenarios**:

1. **Given** an admin and no manual export in progress, **When** they start an export, **Then** a job is created immediately, runs in the background, and shows its status and progress.
2. **Given** a completed export, **When** any current admin of that workspace requests the download, **Then** access is checked at that moment and the download starts through a link valid for at most 10 minutes.
3. **Given** a completed export, **When** a member, a guest, a non-member, or an admin of another workspace requests its status or download, **Then** the request is refused without revealing whether the export exists.
4. **Given** the person who started an export has since lost admin access, **When** they request the download, **Then** it is refused, while other current admins can still download it.
5. **Given** an export is running, **When** two admins start another at the same moment, **Then** neither creates a second job and both are pointed to the running one.
6. **Given** a large download was interrupted after the link expired, **When** the admin resumes, **Then** they are re-authorized and continue the same archive without exporting again.
7. **Given** a workspace with deleted work items, comments, pages and attachments, **When** it is exported, **Then** none of the deleted content appears anywhere in the archive.

---

### User Story 2 - Schedule backups with retention and an owned destination (Priority: P2)

An admin sets a recurring backup (for example nightly), chooses how long backups are kept, and optionally has each one pushed to storage the customer owns.

**Why this priority**: This is the headline adoption metric and the core need of Caldera Health and Grid Finance. It needs only the archive from Story 1.

**Independent Test**: Configure a schedule with 30-day retention and a test bucket, advance time, and confirm that backups are created, delivered, verified and expired on schedule.

**Acceptance Scenarios**:

1. **Given** an admin sets a nightly schedule with 30-day retention, **When** the scheduled time arrives in the workspace's time zone, **Then** a backup is made and appears in backup history with its outcome.
2. **Given** a valid customer bucket, **When** the admin saves it, **Then** a connection test runs, and later backups are delivered there and verified complete.
3. **Given** a saved destination, **When** anyone views it, **Then** its credentials are never shown, only that they are set and when they were changed.
4. **Given** a destination of any type that leads to an internal or otherwise disallowed address, directly, by redirect, or by a later address change, **When** it is saved or used, **Then** no connection to that address is made and the admin sees a generic "destination not allowed" result.
5. **Given** a destination that keeps failing, **When** retries are exhausted, **Then** the backup is marked "created, not delivered", the Plane-held copy is kept for its retention period, and all admins are notified.
6. **Given** a backup older than its retention period, **When** the expiry process runs, **Then** it can no longer be downloaded or restored and its stored file is erased.

---

### User Story 3 - Clone a workspace from an archive (Priority: P3)

An admin creates a new workspace from an archive of a template or production workspace. The clone has its own identity, contains the same live content, and has no effect on the original.

**Why this priority**: It serves the most frequent partner use cases (Vantage Mobility, Northwind Labs) and establishes the safe import path that migration relies on.

**Independent Test**: Clone an exported template on the same instance, compare content and attachments, confirm the source is unchanged, and confirm that hostile archives are rejected.

**Acceptance Scenarios**:

1. **Given** a person who administers the source and is allowed to create workspaces, **When** they clone its archive under an unused workspace address, **Then** a new workspace is created with new identifiers, intact internal links and attachments, and them as its admin.
2. **Given** the requested address is in use, or the person may not create workspaces, **When** they request a clone, **Then** it is refused and nothing is written to any workspace.
3. **Given** an archive altered in any way after it was made, including its transform instructions or attachments, **When** it is imported, **Then** it is rejected before any content is processed.
4. **Given** an archive that names attachment locations, record identifiers or people belonging to another workspace, **When** it is imported, **Then** nothing outside the target is read, copied or changed.
5. **Given** a clone that fails part-way, **When** the failure is recorded, **Then** no partly filled workspace is left available to users.
6. **Given** an archive with members, **When** the clone is configured, **Then** members are not included unless the importer opts in and confirms the preview.

---

### User Story 4 - Migrate or restore into an existing workspace, across instances (Priority: P4)

A migration operator exports on one instance and imports on another (Atlas Manufacturing), or restores a backup into a workspace, keeping identifiers, people and roles where that is safe.

**Why this priority**: It completes the portability promise but depends on every earlier story and carries the highest risk to existing data and access.

**Independent Test**: Export from instance A, import into an existing workspace on instance B using an uploaded file and again from a URL, then compare content, identifiers, members and roles with the preview.

**Acceptance Scenarios**:

1. **Given** an admin of the target with an archive and its portable passphrase, **When** they start a migration, **Then** they first see a preview of record counts, people and access changes, conflicts and unsupported items, and nothing is written until they confirm.
2. **Given** a person who administers the source but not the target, **When** they attempt a migration, **Then** it is refused.
3. **Given** an archive listing people, **When** the import is confirmed, **Then** existing members of the target keep their current access, other people get access only under the rules in FR-041 to FR-046, and no one gains more access than the importer holds.
4. **Given** an identifier in the archive is already used by a record in a different workspace, **When** the preview runs, **Then** the conflict is reported, that other record is never touched, and the importer can continue with new identifiers.
5. **Given** a record was deleted in the target after the archive was made, **When** the archive is restored, **Then** the record is listed as previously deleted and stays deleted unless the admin explicitly includes it.
6. **Given** an encrypted archive from a workspace the caller does not administer, **When** they import it without its portable passphrase, **Then** the system refuses to open it, even if it was made on the same instance.
7. **Given** a restore URL that is disallowed, oversized, too slow or not an archive, **When** the import runs, **Then** it stops within its limits with a clear reason and writes nothing.

---

### User Story 5 - Prove who accessed data and that deletion is honored (Priority: P5)

An auditor needs a trustworthy record of who exported, downloaded, delivered, decrypted or imported workspace data, and assurance that deleted data does not outlive the agreed retention.

**Why this priority**: The controls ship with Stories 1 to 4. This story adds the ability to review them, which Caldera Health and Harbor Legal require contractually.

**Independent Test**: Perform one of each Vault action, including refused ones, then review the audit history and webhook events for completeness and for the absence of secrets.

**Acceptance Scenarios**:

1. **Given** Vault activity, **When** an admin reviews the audit history, **Then** each action shows who, what, when, from where, and its outcome.
2. **Given** an export completes, **When** the workspace has a webhook subscribed to Vault events, **Then** it receives an `export.completed` event containing no download link, storage location or secret.
3. **Given** support performs an emergency recovery, **When** the archive is opened, **Then** the reason and both approvers are recorded and the workspace's admins are notified.
4. **Given** a workspace is permanently deleted, **When** deletion completes, **Then** all its Plane-held archives and keys are erased and no Plane-held copy can be opened, including by the platform recovery process.

---

### Edge Cases

- **Worker dies mid-export**: the job is marked failed after a bounded period without progress, partial files are removed, and the "one export at a time" limit is released. A late worker cannot complete a job already marked failed or release a newer job's limit.
- **Content changes during export**: the archive reflects a consistent view. Records deleted before the export's snapshot point are absent, and no included record refers to a missing one without being reported.
- **Parent deleted, children not yet marked deleted**: comments, attachments and other children of a deleted parent are excluded even if their own deletion has not been processed.
- **Missing attachment file**: the export completes "with warnings" and lists the attachment, rather than silently omitting it.
- **A chunk is missing or damaged**: the archive is not finalized and cannot be downloaded.
- **Empty workspace, no attachments, or one very large attachment**: all export and import successfully.
- **Backup still running when the next is due**: the next run is skipped and recorded. Runs missed in an outage produce one catch-up run, not a backlog.
- **Clock changes**: a scheduled local time that is skipped or repeated produces exactly one run.
- **Schedule creator leaves**: the workspace's schedule continues, and remaining admins can manage it. If the workspace is deactivated or deleted, runs stop.
- **Admin loses access while an import is running**: the import stops before its next write phase and is rolled back or left resumable by another admin.
- **Two imports into the same target**: the second is refused while the first is active.
- **Archive from a newer or unsupported version**: rejected at preview, naming the version needed.
- **Hostile archive**: path escapes, links, special files, duplicate names, extreme compression ratios, excessive record counts or nesting, and self-referencing helpers are all rejected within resource limits.
- **Same email, different person**: an unverified account email, or a single sign-on identity from a different identity provider, never counts as a match.
- **Lost portable passphrase**: it cannot be shown again. The admin makes a new export.
- **Feature turned off with jobs in progress**: new jobs are refused, running jobs finish or are cancelled cleanly, and retention, erasure and audit continue.

## Requirements *(mandatory)*

### Functional Requirements

#### Access and availability

- **FR-001**: Vault MUST be off by default and controlled by a feature switch. While off, no Vault screen or operation is available, but expiry and erasure of existing archives MUST continue.
- **FR-002**: Only current admins of a workspace MUST be able to start, list, view, cancel or download its exports, and view, create, change or delete its backup schedules and destinations.
- **FR-003**: Every Vault operation MUST check the caller's current access on the server when it happens. Holding a job, archive or schedule identifier MUST grant nothing, and one belonging to another workspace MUST be treated as not found.
- **FR-004**: Long-running imports MUST recheck the initiator's authority over the target when work starts and before each write phase. Scheduled backups run on the workspace's own authority.
- **FR-005**: Vault operations MUST require an interactive signed-in session. API keys MUST NOT be accepted in v1.

#### Export content

- **FR-006**: An export MUST include all live workspace content: workspace and project settings, work items and their relationships, states, labels, cycles, modules, views, estimates, intake, pages, comments, reactions, activity and version history, attachments, members, roles and, where present, custom roles and grants. It covers archived content, and projects the initiating admin does not belong to.
- **FR-007**: Exports MUST exclude every deleted record of every type. A record is excluded if it, or anything it belongs to, is deleted. Relationship lists, history and attachments MUST NOT reintroduce deleted records.
- **FR-008**: Archives MUST NOT contain secrets or authentication material, including passwords, sessions, API keys, webhook secrets, integration credentials, invitation tokens, backup destinations and their credentials, or encryption keys held by the system in readable form.
- **FR-009**: Member records in an archive MUST be limited to what reconstruction needs: name, email, single sign-on identity with its issuing provider, and access in that workspace. No data about a person's other workspaces may be included.
- **FR-010**: Private pages, drafts and other owner-only content MUST be included and marked with their owner and privacy. The export screen MUST tell the admin that private projects and owner-only content are included.
- **FR-011**: Each archive MUST represent a consistent point in time and record its format version, source, creation time, content list, record counts and warnings.
- **FR-012**: An archive MUST become available only after every part is present and verified. Partial output MUST never be downloadable, delivered or importable, and MUST be cleaned up on failure or cancellation.

#### Export jobs and download

- **FR-013**: Exports and imports MUST run in the background and report status (queued, running, completed, completed with warnings, failed, cancelled, expired), progress and a safe, understandable failure reason.
- **FR-014**: At most one manual export per workspace MUST be active. Checking and claiming that slot MUST be a single indivisible step, so simultaneous requests cannot both succeed. The slot MUST be released on completion, failure, cancellation or loss of the worker, and only by the job that holds it.
- **FR-015**: Scheduled backups MUST NOT consume the manual export slot, and MUST be limited to one active run per workspace.
- **FR-016**: Each download request MUST be authorized and recorded, then answered with a link limited to that one archive and valid for at most 10 minutes.
- **FR-017**: Download links MUST be given only in direct response to an authorized download request. They MUST NOT be stored for reuse or appear in job status, listings, webhooks, notifications, emails, logs or audit records.
- **FR-018**: Interrupted downloads MUST be resumable for as long as the archive is retained, by obtaining a new authorized link to the same unchanged archive.
- **FR-019**: Archives MUST be stored under unguessable names, MUST NOT be publicly readable, and MUST NOT be reachable through ordinary attachment access. Storage locations MUST NOT be shown to users or external systems.

#### Encryption, keys and recovery

- **FR-020**: Every archive MUST be encrypted before it is stored or delivered, using keys specific to its workspace. One workspace's key MUST NOT open another workspace's archive. Unencrypted temporary data MUST be private to the job and removed when it ends.
- **FR-021**: The admin MUST be able to request a portable passphrase for a manual export or a backup schedule. The system generates it with high strength, shows it once and never stores it in readable form. Replacing a schedule's passphrase affects later backups only.
- **FR-022**: The system MUST open an archive for a user only if they are a current admin of its source workspace on that instance, or supply its portable passphrase. This applies however the archive arrives, and the platform recovery key MUST never be used in an ordinary import.
- **FR-023**: A platform recovery capability MUST exist for customers who lose access. The key material needed to recover MUST be held apart from the running application, so that compromise of the application or its configuration alone cannot open archives.
- **FR-024**: Each recovery MUST be limited to one named archive and require a recorded reason and approval by two authorized people, neither of them acting alone. It MUST be audited, and the workspace's admins MUST be notified. The recovered content MUST go only to a verified representative of the customer.
- **FR-025**: The recovery capability MUST be disclosed to admins, and an admin MUST be able to opt their workspace out for future archives after a warning that loss of access may then be permanent.
- **FR-026**: Workspace and recovery keys MUST be replaceable without making retained archives unreadable, and a compromised key MUST be revocable.

#### Scheduled backups, destinations and retention

- **FR-027**: Admins MUST be able to create, pause, change and delete a backup schedule, using a recurring schedule no more frequent than hourly, evaluated in the workspace's time zone. Invalid schedules MUST be rejected with an explanation.
- **FR-028**: Admins MUST be able to set retention between 1 and 365 days, 30 by default. Manual exports MUST expire after 7 days. The expiry date MUST be shown for every archive.
- **FR-029**: Expired archives MUST become unavailable immediately and their files MUST be erased within 24 hours. Failed erasures MUST be retried and raised to operators.
- **FR-030**: Admins MUST be able to delete any archive early. Permanent deletion of a workspace MUST erase all its Plane-held archives, keys, schedules and destination credentials. From the moment deletion is requested, its backups MUST stop and its archives MUST be unavailable.
- **FR-031**: Admins MUST be able to push backups to Amazon S3, Google Cloud Storage, S3-compatible storage at a supplied address, or an HTTPS endpoint.
- **FR-032**: Destination credentials MUST be stored encrypted, be write-only for all users, and be absent from responses, logs, webhooks, audit records and error messages. Changing a destination's address MUST require its credentials to be entered again.
- **FR-033**: Creating or changing a destination MUST be audited and notified to all workspace admins, because it sends the whole workspace elsewhere.
- **FR-034**: Delivery MUST be verified complete, retried a limited number of times on temporary failure, and reported separately from creation of the backup. HTTPS deliveries MUST carry a signature that lets the receiver verify origin and integrity.
- **FR-035**: The system MUST apply the retention period to copies it wrote to customer buckets, deleting only objects it created and reporting any it cannot delete. The interface MUST state that copies sent to HTTPS endpoints, and copies held elsewhere by the customer, are the customer's responsibility.

#### Outbound request safety

- **FR-036**: Every connection to a user-supplied address, including all bucket types, S3-compatible addresses, HTTPS endpoints, connection tests and restore-from-URL, MUST use encrypted transport with certificate validation and MUST be blocked if it leads to a private, loopback, link-local, cloud metadata, reserved or otherwise internal address, in any address format.
- **FR-037**: The address that is checked MUST be the address that is connected to. All addresses a name resolves to MUST be checked on each connection, and every redirect MUST be checked the same way, limited in number and never forwarded credentials for another host.
- **FR-038**: Self-managed operators, but not workspace admins, MUST be able to allow specific internal addresses for on-premises storage. The list MUST be empty by default.
- **FR-039**: Failures of outbound requests MUST be reported in broad categories that do not reveal internal network details or response content.

#### Import authorization and people

- **FR-040**: Migrating into an existing workspace MUST require the caller to be an admin of the target. Cloning MUST require permission to create workspaces under the instance's existing rules and an unused address, and MUST never write into an existing workspace. Both MUST also satisfy FR-022 for the archive.
- **FR-041**: People, roles and grants in an archive MUST be treated as requests, not as authority. Before any change, the importer MUST see and confirm each person's proposed access, with admin-level access and custom roles highlighted. Including members MUST be off by default for clones and on by default for migrations.
- **FR-042**: No import may grant access exceeding what the importer could grant by hand in the target. Unknown permissions MUST be dropped and reported, and no import may grant instance-level privileges.
- **FR-043**: An existing account MUST be matched only by a verified email, or by a single sign-on identity from the same identity provider. If the two disagree, the person MUST be treated as unmatched.
- **FR-044**: Matched people MUST be added directly only when they already are active members of the archive's source workspace on the same instance, as verified against live data. Everyone else, matched or not, MUST receive an invitation that they must accept. The preview MUST NOT disclose whether an email has an account.
- **FR-045**: Existing target members MUST keep their current access, and people deactivated in the target MUST NOT be reactivated by an import.
- **FR-046**: Invitations MUST follow the instance's existing invitation, seat and sign-up rules and rate limits.
- **FR-047**: Authorship in imported content MUST be linked to a real account only when that person matched under FR-043 and is, or becomes, a member of the target. Otherwise it MUST appear as an imported name that cannot be mistaken for a verified account. Owner-only content whose owner is absent MUST stay hidden from everyone, including admins, until the owner joins, and be reported by count.

#### Import integrity, transforms and content

- **FR-048**: Imports MUST accept an archive held by Vault, an uploaded file, or an HTTPS address. All three MUST go through the same checks.
- **FR-049**: The archive's origin and integrity MUST be verified by a signature from the source instance covering everything in it: content, attachments, content list, transform instructions, helpers, members and roles. A checksum stored inside the archive is not sufficient. Verification MUST succeed before any content is interpreted.
- **FR-050**: Archives from an instance the target does not already trust MUST show the source's identity fingerprint, which the importer must confirm against the one shown on the source instance. Unsigned, altered or unverifiable archives MUST be rejected with no override.
- **FR-051**: A valid signature MUST NOT exempt an archive from any other check. All archive content MUST be treated as untrusted input.
- **FR-052**: Unpacking MUST reject unsafe paths, links, special files and undeclared or duplicate entries, and MUST enforce limits on total size, compression ratio, entry count, record size, nesting and processing time.
- **FR-053**: Transform instructions MUST be limited to: map enumerated values, rename a field, set numeric order, build text from a template, look up a value by path, and call a helper. All instructions MUST be validated before any is applied, and an unknown or invalid one MUST reject the import.
- **FR-054**: Transforms MUST only read and write plain data within the archived record being processed. Lookups and templates MUST NOT reach live records, system objects, configuration or hidden properties, and numeric ordering MUST allow only basic arithmetic on the record's position and constants.
- **FR-055**: Transforms MUST NOT set or alter identifiers, workspace or project ownership, authorship, membership, roles, grants, privacy, deletion state or attachment locations.
- **FR-056**: Helpers defined in an archive MUST be composed only of the allowed operations and built-in helpers (make a slug, current time, new identifier). They MUST NOT replace a built-in helper, call themselves directly or indirectly, or exceed limits on count, depth, output size and processing time.
- **FR-057**: After transformation, every record MUST pass the same validation and content sanitization as content entered through the product. Attachments MUST meet the target's file type and size rules and be served with the same protections.
- **FR-058**: Attachments MUST be restored only from the files inside the archive, into new locations chosen by the target. Locations recorded in the archive MUST be used only as labels and never to read or write storage.
- **FR-059**: Every record written MUST belong to the target. Every reference MUST resolve to a record in the same import or the target, and any other reference MUST be removed and reported.
- **FR-060**: Clone MUST assign new identifiers to everything and update all internal references, including mentions, embedded images and links in rich text.
- **FR-061**: Migrate MUST preserve identifiers where they are free. An identifier used outside the target MUST never cause that record to be read, disclosed or changed. The preview reports only that a conflict exists and offers new identifiers.
- **FR-062**: Records already in the target MUST be left unchanged by default. The admin MAY choose to replace them with the archived version. Records the target knows were deleted MUST stay deleted unless explicitly included. Records created since the archive MUST never be removed.
- **FR-063**: Imported records MUST be live. Any record marked deleted in an archive MUST be skipped and reported rather than restored as live.
- **FR-064**: Imports MUST show a preview and require confirmation before writing, and MUST apply exactly what was confirmed. If the archive or the target's relevant state has changed, a new preview MUST be required.
- **FR-065**: A failed clone MUST leave no usable workspace. A failed or cancelled migration MUST leave the target as it was before, or be safely resumable without duplicates. At most one import per target may be active.
- **FR-066**: Imports MUST NOT send notifications, trigger automations or emit per-record webhooks for imported history. Only confirmed invitations and Vault's own completion messages are sent.
- **FR-067**: On completion, the importer MUST receive a report of records written, skipped, transformed, conflicting and dropped, reconciled against the archive's counts.
- **FR-068**: Archives from any supported earlier version MUST be importable. Archives from newer or unsupported versions MUST be rejected at preview.

#### Limits, audit and notification

- **FR-069**: Restore-from-URL MUST be limited to 5 attempts per hour per person and 20 per day per workspace. Downloads MUST have size, time and minimum-speed limits enforced during transfer rather than trusting the remote server's declared size. Operators MUST be able to adjust all limits.
- **FR-070**: Vault work MUST be bounded per workspace so that one workspace's jobs cannot prevent others from progressing or noticeably slow normal product use.
- **FR-071**: The system MUST keep an audit record of every export, download request, archive deletion and expiry, schedule or destination change, delivery, import preview, confirmation and outcome, access granted by import, passphrase creation, key change and recovery, including refused attempts. Each record MUST state who, what, when, network origin and outcome.
- **FR-072**: Audit records MUST NOT be editable or removable by workspace users, MUST be viewable by the workspace's admins, and MUST be kept for at least 365 days, including after the archive is erased.
- **FR-073**: Links, passphrases, keys, credentials, storage locations and private parts of restore addresses MUST NOT appear in audit records, request logs, webhook history, error reports or job failure reasons.
- **FR-074**: The system MUST offer signed webhook events for completed and failed exports, backups, deliveries and imports, only to webhooks explicitly subscribed to Vault events. They carry the job identifier, workspace, type, initiator identifier, times, outcome, size and archive checksum, and nothing listed in FR-073.
- **FR-075**: Admins MUST be notified of failed backups or deliveries, destination changes and recovery use. The initiator MUST be notified when their export or import finishes.

### Key Entities *(include if feature involves data)*

- **Export Job**: one request to produce an archive, manual or scheduled. Has a workspace, initiator, status, progress, warnings, failure reason and times. Produces at most one archive.
- **Archive**: an encrypted, signed, point-in-time copy of a workspace. Has a source, format version, size, checksum, record counts and expiry date. Belongs to its source workspace.
- **Archive Manifest**: the signed description inside an archive: version, source, content list, counts, transform instructions, helpers and attachment labels.
- **Workspace Key**: the key material protecting one workspace's archives, optionally recoverable by the platform.
- **Portable Passphrase**: a customer-held secret for one manual export, or for a schedule's backups. Never retained by the system.
- **Backup Schedule**: a workspace's recurrence, time zone, retention and state, with an optional destination and a run history.
- **Backup Destination**: a customer-owned bucket or HTTPS endpoint with write-only credentials and last-delivery state.
- **Delivery**: one attempt series to send an archive to a destination, with its outcome and whether the remote copy has expired.
- **Import Job**: a request to write an archive into a target, as clone or migrate. Has an importer, source, options, confirmed preview, status and final report.
- **Archived Member**: a person's identity reference and proposed access. It grants nothing until confirmed and, where required, accepted.
- **Transform Instruction / Helper**: a constrained, declarative data change carried by an archive.
- **Trusted Source**: an instance identity whose signatures a target has accepted.
- **Audit Record**: an unalterable account of one Vault action or refused attempt.
- **Recovery Request**: a one-archive emergency access request with reason, two approvers and outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An admin can start a workspace export in under 1 minute without help, and 95% of first attempts end in a successful download.
- **SC-002**: A workspace with 100,000 work items exports in under 20 minutes, excluding attachment transfer beyond 10 GB, with no noticeable slowdown for people using the product.
- **SC-003**: In the validation suite, 100% of exportable records, relationships and attachments match after a round trip in both modes, apart from differences the specification requires and the report lists.
- **SC-004**: Zero deleted records appear in archives across tests that delete every supported record type, directly and through its parent.
- **SC-005**: 100% of attempts to view, download, open, import or alter data without the required access are refused, across every role, former members, and workspaces on the same instance.
- **SC-006**: 100% of altered, unsigned or hostile archives in the security test set are rejected without changing any workspace, exceeding resource limits or affecting other jobs.
- **SC-007**: Zero connections reach disallowed addresses across the outbound test set, covering every destination type, redirects and names that change address after being checked.
- **SC-008**: Across 1,000 bursts of simultaneous export requests, there is never more than one active manual export per workspace, and an abandoned slot is available again within 15 minutes.
- **SC-009**: At least 99% of scheduled backups start within 15 minutes of their scheduled time, and admins hear of every failed one within 1 hour of its final failure.
- **SC-010**: 100% of expired archives are unavailable at expiry and erased within 24 hours.
- **SC-011**: Reviewers can account for 100% of Vault actions in a test period from the audit history alone, and a scan of all logs, events and records finds no secrets or usable links.
- **SC-012**: 60% of enterprise workspaces have an active backup schedule within 90 days of general availability.
- **SC-013**: No one gains access through an import that the importer did not confirm, in 100% of tested imports.

## Assumptions

### Decisions that change or tighten the PRD

These were made without stakeholder input and should be reviewed by the PRD's owners.

- **Downloads are for admins, not all members** (PRD §6.2). Archives include private projects and other people's private content, and guests are members too. Who can download is contractual for Harbor Legal.
- **Download links are not stored, reused or returned by job status** (PRD §6.2, Appendix B). Anyone holding such a link needs no sign-in, so sharing one through status would outlive an access change. A fresh authorized link meets the resume need equally well.
- **Storage locations are left out of webhooks and job status** (PRD §6.2, Appendix B). Job identifier and checksum serve monitoring needs without them.
- **Audit uses a dedicated record rather than `APIActivityLog`** (PRD §6.2). In this repository that log covers only API-key requests and stores request and response bodies, so it would miss session downloads and could capture secrets.
- **The recovery key is kept, with controls** (PRD §6.9). A single key in the service environment would open every customer's archives if the application were compromised. Separation, dual approval, notification and opt-out keep the support benefit.
- **The outbound guard covers every user-supplied address** (PRD §6.3, §6.8), including S3-compatible addresses, which the PRD leaves unguarded, and goes beyond the PRD's short list of blocked ranges.
- **A signature replaces the embedded content hash as the integrity control** (PRD §6.5). Anyone altering an archive could also recompute a hash stored inside it.
- **Archived attachment paths are never used to copy stored objects** (PRD §6.4, §6.6). A crafted path could otherwise copy another workspace's files.
- **Membership is confirmed, capped and usually by invitation** (PRD §6.4). Archives can be edited by their holders, so they cannot be allowed to grant access or add people without consent.
- **Migrate cannot always preserve identifiers** (PRD §6.4). Within one instance the source's records still hold them, so conflicts are reported and new identifiers offered.
- **Deleted records are skipped on import, not revived** (PRD §6.7). Clearing the deletion mark would undo deletions customers rely on.
- **The manual export limit is claimed in one step** (PRD §6.10). The PRD's check followed by a separate set allows two exports to start together.

### Open questions resolved with defaults

- **Retention**: 30 days for backups (1 to 365 allowed) and 7 days for manual exports. Storage-cost attribution is a commercial decision outside this feature, though archive sizes are recorded to support it.
- **Deletion versus backups**: content deleted after a backup was made remains in that backup until it expires or is deleted early. Retention is therefore the maximum time deleted content persists in Plane-held backups, and is disclosed when a schedule is set.
- **Custom helpers**: allowed, limited as in FR-053 to FR-056.
- **Restore-from-URL limits**: as in FR-069.
- **Customer-managed keys**: out of scope for v1.
- **Cross-instance opening**: portable passphrases fill a gap in the PRD, since neither the workspace key nor the recovery key exists on another instance.
- **Getting an archive to the target**: direct upload is added to the PRD's restore-from-URL so that operators need not host archives, and so clone and migrate are usable before the restore-from-URL phase.

### Scope

- Out of scope: per-user "download my data" requests, high availability and replication, field-level redaction, scheduled or continuous sync between workspaces, partial or per-project export, and importing other vendors' formats.
- The existing work item export (CSV, Excel, JSON) is unchanged and remains separate.
- Personal account data not belonging to the workspace, such as profile preferences, notifications and recent visits, is not exported.
- Web is the supported interface. All user-facing text follows the product's existing translation and accessibility practice.
- Delivery follows the PRD's phases 0 to 5. Each phase must include the access, safety, retention and audit requirements that apply to what it exposes, rather than deferring them.

### Dependencies

- **Grants model**: not present in this repository. Until it ships, "admin" means the existing workspace Admin role, only built-in roles are carried, and custom roles or grants found in an archive are reported and dropped. Vault switches to Grants, including `workspace.settings`, when available.
- **Outbound protection**: the `plane.utils.ssrf` module named in the PRD does not exist. The repository's existing guarded outbound capability (`plane.utils.url_security` and `plane.utils.ip_address`) is expected to be the basis, extended to cloud storage connections.
- **Soft deletion**: related records are marked deleted by a background process after their parent, which is why FR-007 also tests ancestors.
- **Attachment copying**: the existing `copy_s3_object` routine copies between stored locations for rich-text assets within a workspace. It does not itself satisfy FR-058.
- Existing sign-in, workspace creation rules, invitations, webhooks, background jobs and object storage are reused. A key management facility is needed that works for both Cloud and self-managed installations.
- The PRD's operation paths under `/api/workspaces/<slug>/` and its `.plane` file extension are treated as the intended external contract, amended by the decisions above.
- The PRD's target dates (self-managed 1.11, Cloud availability 2026-08-18) precede this specification's creation date and need to be re-confirmed by its owners.
