# Feature Specification: Workspace Export, Backup & Migration ("Vault")

**Feature Branch**: `001-workspace-vault`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Workspace Export, Backup & Migration Service ("Vault") — v2, doc rev 11 (2026-04-02), epic DATA-3380. A unified workspace data service: access-controlled full-fidelity export, scheduled backup with optional push to customer-owned destinations, and migrate/clone of an archive into another workspace on the same or a different instance."

Where this specification intentionally differs from the PRD, the difference and its reason are listed under [Decisions that change the PRD](#decisions-that-change-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export a workspace and download it securely (Priority: P1)

A workspace admin starts a full export from workspace settings, watches its progress, and downloads one encrypted archive when it is ready. Nobody without admin rights in that workspace can obtain the archive, even with a copied link or job reference.

**Why this priority**: Every other capability depends on a complete, protected archive. Export with secure download is useful on its own for compliance and portability.

**Independent Test**: Populate a workspace with every supported content type, including deleted items; export and download as an admin; verify the archive's contents against the workspace; confirm that every other type of user is refused.

**Acceptance Scenarios**:

1. **Given** an admin of a workspace with no manual export running, **When** they start an export, **Then** the job is accepted immediately, runs in the background, and shows its status until completed or failed.
2. **Given** a completed export, **When** an admin of that workspace downloads it, **Then** they receive the archive through a link that stops working within 10 minutes, and the download is audited.
3. **Given** a completed export, **When** a member, a guest, an admin of another workspace, or a signed-out person requests its status or download, **Then** the request is refused without revealing whether the export exists.
4. **Given** an admin who started an export and was then demoted or removed, **When** they request the download, **Then** it is refused.
5. **Given** a download of a large archive that was interrupted, or continued on another device, **When** the admin requests it again, **Then** their access is checked again, a fresh link is issued, and the transfer can resume from where it stopped.
6. **Given** a manual export is running, **When** any admin starts another, including at the same instant, **Then** exactly one job runs and the other request reports the export already in progress.
7. **Given** a deleted work item with comments and attachments, and a live work item with one deleted comment and one deleted attachment, **When** the workspace is exported, **Then** none of the deleted content is in the archive, including content that belongs to a deleted parent.

---

### User Story 2 - Schedule backups and push them to our own storage (Priority: P2)

An admin sets a recurring backup, chooses how long backups are kept, and optionally has each one pushed to storage the organization owns. Admins learn promptly when a backup or a push fails.

**Why this priority**: This is the main enterprise adoption driver and is measured by a rollout success metric. It needs only the export engine from Story 1.

**Independent Test**: Schedule a backup with a short retention and a test destination; let it run; verify the stored copy, the pushed copy, removal at expiry, and notifications when the destination is broken.

**Acceptance Scenarios**:

1. **Given** an admin, **When** they save a nightly schedule with 30-day retention, **Then** backups run at that time in the workspace's timezone and each is removed after 30 days.
2. **Given** a valid destination bucket, **When** a backup completes, **Then** the encrypted archive is delivered there and the delivery result appears in the backup history.
3. **Given** a destination of any type whose address is, resolves to, or redirects to an internal network address, **When** an admin saves it or a backup pushes to it, **Then** it is refused and nothing is sent.
4. **Given** a destination that was public when saved, **When** its name later resolves to an internal address, **Then** the push is refused at delivery time.
5. **Given** saved destination credentials, **When** anyone views the configuration, **Then** the secret values are never shown; they can only be replaced or removed.
6. **Given** a destination that is unreachable, **When** delivery fails after its retries, **Then** the platform-stored backup is still kept, the delivery is marked failed, and workspace admins are notified.
7. **Given** a previous backup of the same workspace is still running, **When** the next scheduled run is due, **Then** the new run is skipped and recorded as skipped.

---

### User Story 3 - Clone a workspace from an archive (Priority: P2)

An admin creates a fresh workspace from an archive of an existing one, for example a "Template" workspace for a new engagement or a staging copy of production. The clone is independent of its source.

**Why this priority**: Cloning is a frequent design-partner use case and exercises the import pipeline without touching any existing workspace.

**Independent Test**: Export a template workspace, clone it, and compare content, relationships and attachments; then change each workspace and verify that the other is unaffected.

**Acceptance Scenarios**:

1. **Given** an archive the caller is entitled to use and an unused workspace address, **When** they clone it, **Then** a new workspace is created with new identifiers, the caller is its admin, and all internal references point within the new workspace.
2. **Given** an instance where the caller may not create workspaces, **When** they attempt a clone, **Then** it is refused.
3. **Given** the requested workspace address already exists, **When** a clone is attempted, **Then** it is refused and the existing workspace is untouched.
4. **Given** an archive whose member list assigns admin rights, **When** the importer reaches the review step, **Then** they see the people and roles that would be granted, and nobody gains access without the importer's confirmation.
5. **Given** a clone that fails partway, **When** it ends, **Then** no partially populated workspace is left visible.

---

### User Story 4 - Migrate into an existing workspace, including from another instance (Priority: P3)

An admin exports from one instance, for example self-managed, and imports into an existing workspace on another, for example Cloud, keeping the original identifiers so references continue to work.

**Why this priority**: High value for migrating customers, but it depends on all earlier pieces and carries the greatest risk to existing data.

**Independent Test**: Create a transferable archive on instance A, import it into an empty workspace on instance B, and verify identifiers, content, attachments and people. Repeat with altered archives and conflicting identifiers.

**Acceptance Scenarios**:

1. **Given** a transferable archive and its transfer secret, **When** an admin of the target workspace imports it on another instance, **Then** the content appears there with its original identifiers.
2. **Given** the caller is not an admin of the target workspace, **When** they attempt a migration, **Then** it is refused, whatever rights they hold in the source workspace.
3. **Given** an archive altered in any part, including its instructions, attachments or member list, **When** it is imported, **Then** it is rejected before any content is processed.
4. **Given** an archived identifier already belongs to a record in a different workspace, **When** the import is checked, **Then** the import stops before writing anything, and neither the other record nor its workspace is changed or identified.
5. **Given** an archived identifier already exists in the target workspace, **When** the import runs, **Then** the target's version is kept and the skipped item is listed in the import report.
6. **Given** archived people unknown to the target, **When** the import completes, **Then** they receive pending invitations rather than immediate access.

---

### User Story 5 - Restore from a web address (Priority: P3)

An admin starts an import by giving the web address of an archive held in the organization's own storage, instead of uploading it.

**Why this priority**: A convenience for large archives; the import itself works without it.

**Independent Test**: Host a valid archive and import it by address; repeat with internal, redirecting, oversized, slow and non-archive addresses.

**Acceptance Scenarios**:

1. **Given** a public secure address of a valid archive, **When** an authorized admin starts an import, **Then** the archive is fetched and goes through exactly the same checks as an uploaded one.
2. **Given** an address that is, resolves to, or redirects to an internal address, **When** an import is started, **Then** it is refused with a general message that does not disclose anything about the internal network.
3. **Given** an address that returns more data than the allowed size or never finishes, **When** it is fetched, **Then** the fetch stops at the limit and partial data is discarded.

---

### User Story 6 - Prove who accessed workspace data and that deletion is honored (Priority: P2)

A compliance reviewer, through a workspace admin, can see who exported, downloaded, pushed, imported or recovered archives, and can rely on archives being removed on schedule.

**Why this priority**: Deletion guarantees and download control are contractual for design partners, so this must be in place before partner rollout.

**Independent Test**: Perform every Vault action, successful and refused, and match each to an audit entry; advance past retention and verify removal.

**Acceptance Scenarios**:

1. **Given** any Vault action, **When** an admin views the audit history, **Then** they see who acted, what they did, when, from where, and the outcome, without any link, secret or credential.
2. **Given** a workspace webhook subscribed to export events, **When** an export completes, **Then** it receives an event with job details but no download link, storage location or key material.
3. **Given** an archive whose retention has ended, **When** the retention process next runs, **Then** the archive is permanently removed and can no longer be downloaded or imported.
4. **Given** platform support needs to recover an archive for a customer, **When** recovery is performed, **Then** it requires a recorded reason and approval by a second person, and the workspace's admins are notified.

---

### Edge Cases

- **Crashed job**: a manual export whose worker dies does not block the workspace indefinitely; it is marked failed and a new one can start within 30 minutes. A late finish of the old job must not release or overwrite the newer one.
- **Missing part**: if any part of a large export is missing or damaged, the export fails; an incomplete archive is never offered.
- **Edits during export**: content edited during an export may appear in its old or new form, but references within the archive must still resolve.
- **Deletion during export**: content deleted after the export started may be in that archive; it is absent from the next one.
- **Unavailable attachment**: if a stored attachment file is missing, the export completes with a warning naming the item rather than silently omitting it.
- **Admin loses rights during an import**: rights are checked again immediately before writing begins; the import stops if they have been lost.
- **Workspace deleted**: its schedules and pushes stop at once and its archives become unavailable. They are permanently removed with the workspace.
- **Destination owner leaves**: when the admin who configured a destination loses admin rights, platform-stored backups continue but pushes pause until another admin confirms the destination.
- **Lost transfer secret**: it cannot be shown again; the admin creates a new export.
- **Hostile archive**: files that escape the archive, links, duplicate names, extreme compression, enormous record counts, and self-referencing or runaway transform instructions are all rejected within fixed limits.
- **Unsupported version**: an archive from a newer or unsupported version is rejected with a message naming both versions.
- **No matching person**: content whose author is not a member of the target keeps the author's name as plain text attribution; it is never attributed to a different person's account.
- **Private pages**: a private page stays private to its original owner after import. If the owner has not joined the target, it is visible to nobody, and the report gives only a count.
- **Feature switched off**: new Vault actions and scheduled runs stop, while retention removal continues.

## Requirements *(mandatory)*

### Functional Requirements

#### Export and archive contents

- **FR-001**: Workspace admins, and only they, MUST be able to start a manual export, which runs in the background and reports queued, running, completed or failed, with a readable reason for failure.
- **FR-002**: An archive MUST be a single encrypted file containing a manifest, the workspace's data and its attachments.
- **FR-003**: An archive MUST include all live workspace content: projects, work items (including archived, draft and intake items), comments, pages, cycles, modules, views, labels, states, estimates, relationships, attachments, active members and custom roles.
- **FR-004**: An archive MUST NOT include deleted records of any type, records whose parent is deleted, or files marked as deleted. This MUST hold identically for every content type, regardless of how each is read.
- **FR-005**: An archive MUST NOT include credentials or secrets: passwords, sessions, access tokens, invitation tokens, webhook secrets, integration credentials, backup destination credentials or encryption keys. Personal data about members MUST be limited to email, display name, sign-in identity reference and role.
- **FR-006**: Before starting an export, the admin MUST be told that it covers the whole workspace, including private pages and projects they do not belong to.
- **FR-007**: At most one manual export per workspace MUST be in flight, guaranteed under simultaneous requests and recoverable after a crashed job.
- **FR-008**: Large exports MUST be processed in parts, and an archive MUST be published only once, after every part is verified present and intact.

#### Download

- **FR-009**: Viewing export status and downloading an archive MUST require a signed-in user who is, at that moment, an active admin of the workspace that owns the export. The export MUST be looked up within that workspace, so a job reference from another workspace is treated as not found.
- **FR-010**: Each authorized download request MUST issue its own link, valid for no more than 10 minutes. Links MUST NOT be stored, reused for another request, returned by the status view, or written to logs, audit entries, notifications or webhooks.
- **FR-011**: Interrupted downloads MUST be resumable by making a new authorized request.
- **FR-012**: Archive storage locations MUST be unguessable, not publicly readable, and MUST NOT be disclosed by the status view or webhooks.

#### Scheduled backups and destinations

- **FR-013**: Workspace admins, and only they, MUST be able to create, view, change, pause and delete backup schedules and destinations. Schedules use the workspace's timezone and run at most once per hour.
- **FR-014**: Backup retention MUST be configurable from 1 to 365 days, with a default of 30 days. Manual exports MUST be retained for 7 days. Admins MUST be able to delete an archive earlier.
- **FR-015**: Supported destinations MUST be Amazon S3, Google Cloud Storage, S3-compatible storage at a customer-supplied address, and a customer-supplied HTTPS address.
- **FR-016**: Destination credentials MUST be encrypted when stored, never displayed or returned after saving, and never written to logs, errors or audit entries. Changing a destination's address MUST require its credentials to be entered again.
- **FR-017**: Archives MUST be encrypted before leaving the platform. HTTPS deliveries MUST carry a signature that lets the receiver verify the sender and content.
- **FR-018**: Failed deliveries MUST be retried up to 3 times, then recorded and notified to workspace admins. A failed delivery MUST NOT remove the platform-stored backup.
- **FR-019**: A scheduled run MUST be skipped and recorded if the workspace's previous scheduled backup is still running. Manual and scheduled exports MUST NOT block each other.
- **FR-020**: Pushes to a destination MUST pause when the admin who last confirmed it loses admin rights, until another admin confirms it. Remaining admins MUST be notified.
- **FR-021**: The interface MUST state that copies in customer-owned destinations are outside platform retention and deletion.

#### Outbound connection safety

- **FR-022**: Every connection to a customer-supplied address MUST be guarded: all destination types, including S3-compatible storage, connection tests, and restore from a web address. Only secure (HTTPS) addresses are allowed.
- **FR-023**: Except as allowed by FR-025, the guard MUST refuse any address that is not publicly routable, for both IPv4 and IPv6, including loopback, private, link-local, cloud metadata, shared, reserved and multicast ranges, and IPv4 addresses embedded in IPv6. If a name resolves to several addresses, any refused address refuses the request.
- **FR-024**: The connection MUST go to the same address that was checked, and the check MUST be repeated for every connection and every redirect.
- **FR-025**: Only the operator of an instance MUST be able to allow specific internal addresses, for on-premises storage. Workspace admins cannot, and Cloud allows none.
- **FR-026**: Fetches and deliveries MUST stop at the size limit or after 6 hours, whichever comes first, and errors shown to users MUST NOT reveal internal addresses or response contents.

#### Import authorization

- **FR-027**: Migrating MUST require the caller to be an active admin of the target workspace, checked at request time and again immediately before writing.
- **FR-028**: Cloning MUST always create a new workspace, MUST require the caller to be allowed to create workspaces on that instance, and MUST be refused if the address is in use.
- **FR-029**: Holding an archive file MUST NOT be sufficient to import it. The caller MUST either be a current admin of the archive's source workspace on the same instance, or provide the archive's transfer secret.
- **FR-030**: Admins MUST be able to make an export or backup schedule transferable, which produces a transfer secret that is shown once, is not stored in readable form, and is never placed in the archive. Importing on another instance MUST require this secret and MUST NOT require either instance's own keys.
- **FR-031**: At most one import per target workspace MUST run at a time. Imports from a web address MUST be limited to 10 per workspace and per user per hour.

#### Archive integrity and safe processing

- **FR-032**: The authenticity and integrity of the whole archive, including the manifest, transform instructions, helpers, member and role lists, data and attachments, MUST be verified before any of it is interpreted. Verification MUST depend on a secret or key that someone altering the archive does not have; a checksum carried inside the archive is not sufficient.
- **FR-033**: Every archive MUST be treated as untrusted even when verification succeeds. Unpacking MUST stay within an isolated area; entries with unsafe paths, links or duplicate names MUST be rejected; and limits MUST apply to archive size, expanded size, compression ratio, file count and record count.
- **FR-034**: Transform instructions MUST be limited to a fixed set: remap a value, rename a field, set numeric order, build text from a template, look up a value, and call a named helper. Each instruction MUST be validated in full before any is applied. Nothing in an archive may be executed as code.
- **FR-035**: Transforms MUST only read plain data belonging to the archived record being processed and its related archived records. Templates MUST support only simple positional substitution, and ordering MUST support only basic arithmetic on the item's position and constants. Transforms MUST have no access to live platform data, configuration, files or network.
- **FR-036**: Transforms MUST NOT set or alter identifiers, workspace or project ownership, authorship, deletion status, members, roles or permissions, or any field not allowed for that content type.
- **FR-037**: Custom helpers MUST be composed only of the same fixed instructions and built-in helpers. They MUST NOT call other custom helpers, themselves or replace built-in ones, and MUST be subject to limits on number, work performed and output size.
- **FR-038**: After transformation, every record MUST pass the same validation and content sanitization as content entered normally.

#### Import results

- **FR-039**: Before writing, the importer MUST see a summary of content counts, conflicts, people, roles and warnings, and MUST confirm it.
- **FR-040**: Cloning MUST assign new identifiers and rewrite every internal reference. Migrating MUST preserve identifiers.
- **FR-041**: An import MUST never read, change or attach content belonging to any workspace other than its target. An identifier already used outside the target MUST stop a migration before writing, without disclosing where it is used; the message MUST suggest cloning instead.
- **FR-042**: When an identifier already exists in the target, the target's record MUST be kept and the skipped item reported. If that record was deleted in the target, it MUST be restored only when the importer explicitly chooses to restore deleted items.
- **FR-043**: Any archived record marked as deleted MUST be skipped and reported, never restored as live.
- **FR-044**: Attachments MUST be restored only from files inside the archive, to new storage locations chosen by the platform within the target workspace. Paths in the manifest MUST only identify files within the archive and MUST NOT select any stored object to read or write. Normal upload type and size rules apply.
- **FR-045**: A failed or cancelled import MUST leave no partial content visible, and MUST leave an existing target as it was before the import.
- **FR-046**: Importing MUST NOT send notifications, trigger automations or emit webhooks for individual imported records.
- **FR-047**: Every import MUST produce a report with expected and actual counts per content type, skipped items and warnings, visible to admins of the target.

#### People and roles

- **FR-048**: The importer MUST be able to include or leave out members, and MUST review the people and roles before anyone is given access. Assignments with admin rights MUST be highlighted and confirmed separately.
- **FR-049**: An existing user MUST be added directly only when the platform's own records on the same instance show that they are a current member of the source workspace. Everyone else MUST receive an invitation and gain access only by accepting it.
- **FR-050**: People MUST be matched by verified email, or by sign-in identity only when it comes from the same trusted identity provider. Conflicting or ambiguous matches MUST become invitations to the archived email.
- **FR-051**: An import MUST NOT change the role of anyone already in the target, and MUST NOT grant any permission that the importer does not hold in the target.
- **FR-052**: Imported custom roles MUST NOT overwrite or widen existing roles. Permissions not recognized by the target MUST be dropped and reported.
- **FR-053**: The interface MUST NOT reveal whether an archived email belongs to an existing platform account unless that person already shares the source workspace on the same instance.

#### Encryption, recovery and deletion

- **FR-054**: Every archive MUST be encrypted at rest with keys specific to its workspace, so that exposure of one workspace's keys does not expose another's. Keys MUST be rotatable without making retained archives unreadable.
- **FR-055**: Platform-assisted recovery MUST be possible, but the recovery key MUST be unique to each instance, and the services that run ordinary exports and imports MUST NOT be able to decrypt with it. Each use MUST be limited to one named archive and require a recorded reason and a second person's approval.
- **FR-056**: Workspace admins MUST be told that platform recovery exists, notified whenever it is used, and able to turn it off for future archives after acknowledging that lost access then becomes permanent.
- **FR-057**: Expired or deleted archives MUST be permanently removed within 24 hours, including incomplete parts and temporary files. Permanent deletion of a workspace MUST remove its archives and every copy of its keys, including recovery copies.

#### Audit and rollout

- **FR-058**: Every start, completion, failure, refusal, download, deletion, delivery, import, configuration change and recovery MUST be recorded with the person, workspace, job, time, network origin and outcome. Entries MUST cover browser and programmatic use, be read-only, and be kept for at least 365 days.
- **FR-059**: Workspace webhooks MUST be able to subscribe to export completion events. Existing webhooks MUST NOT be subscribed automatically. The event MUST contain only the job reference, workspace, initiator, trigger, status, times, size and content counts.
- **FR-060**: Admins MUST be able to see the storage used by their workspace's archives.
- **FR-061**: All Vault functions MUST be controlled by a feature switch, enforced on the server as well as hidden in the interface, and off by default.
- **FR-062**: The existing work-item export MUST continue to work unchanged.

### Key Entities *(include if feature involves data)*

- **Export job**: One attempt to produce an archive; belongs to a workspace; has a trigger (manual or scheduled), initiator, status, progress, content counts, warnings and expiry.
- **Archive**: The encrypted file from a completed export; has a format version, size, source workspace, retention date and whether it is transferable.
- **Manifest**: The archive's description of itself: format version, source, content list, integrity information, transform instructions and custom helpers.
- **Backup schedule**: A workspace's recurrence, retention period, state (active or paused) and optional destination.
- **Backup destination**: A customer-owned storage location, with type, address, protected credentials, and the admin who last confirmed it.
- **Delivery**: One attempt sequence to push an archive to a destination, with its outcome.
- **Import job**: One clone or migration; has an archive source, target workspace, mode, initiator, choices about people and deleted items, status and report.
- **Transform instruction / custom helper**: A declarative change applied to archived records during import.
- **Archived member and role**: A person reference and proposed access; a proposal only, until reviewed and confirmed.
- **Workspace archive key**: The key protecting a workspace's archives, with an optional recovery copy.
- **Transfer secret**: A one-time-displayed secret that allows an archive to be opened on another instance.
- **Audit entry**: An unalterable record of a Vault action.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A workspace with 100,000 work items is exported in under 20 minutes.
- **SC-002**: An admin can start an export in under 1 minute, and configure a nightly backup with a destination in under 5 minutes, without assistance.
- **SC-003**: 60% of enterprise workspaces have an active backup schedule within 90 days of availability.
- **SC-004**: In the validation suite, 100% of live records, relationships and attachments match their source after clone and migrate, with every intentional exclusion listed in the report.
- **SC-005**: In the validation suite, no deleted record of any content type and no secret appears in any archive.
- **SC-006**: 100% of download, import and configuration attempts by users without the required current rights are refused in tests covering every role, removed users and cross-workspace job references.
- **SC-007**: 100% of altered, malformed and hostile archives in the security suite are rejected with no change to any workspace.
- **SC-008**: 100% of attempts in the security suite to reach internal addresses, through every destination type and restore from a web address, are blocked.
- **SC-009**: In 1,000 trials of simultaneous export requests, no workspace ever has more than one manual export running.
- **SC-010**: 99% of due scheduled backups complete or are reported to admins as failed within 24 hours; no failure goes unreported.
- **SC-011**: 100% of expired archives are permanently removed within 24 hours of expiry.
- **SC-012**: 100% of Vault actions performed in acceptance testing can be traced to a person and an outcome in the audit history.

## Assumptions

No one was available to answer questions, so each open point was resolved as follows.

### Decisions that change the PRD

These need confirmation from the PRD's owners. The specification applies the decision until told otherwise.

| PRD statement | Decision | Reason |
|---|---|---|
| Any workspace member may download (§6.2) | Current workspace admins only (FR-009) | "Member" can include guests. An archive contains private projects and pages most members cannot see, and who can download is contractual for a design partner. |
| The download link is stored, reused and returned by the status view (§6.2) | A new link per authorized request, never stored (FR-010) | A stored link works for anyone who obtains it and outlives the access check. Resuming is still supported. |
| Status and webhook include the storage key (§6.2, Appendix B) | Omitted; the job reference is used for correlation (FR-012, FR-059) | It discloses internal storage details to outside systems and serves no need that the job reference does not. |
| The outbound guard covers HTTPS destinations and, "where applicable", fetches; it checks a short list of ranges (§6.8) | It covers every customer-supplied address, all non-public ranges, redirects and the actual connection (FR-022 to FR-024) | An S3-compatible address is equally customer-controlled, and a check made separately from the connection can be bypassed. |
| `content_hash` in the manifest proves integrity (§6.5) | Whole-archive verification that depends on a key (FR-032) | Anyone altering the files can recompute the hash, and it does not cover the instructions, people or attachments. The field may remain as a corruption check. |
| Attachments are placed using manifest paths (§6.4, §6.6) | Files come only from the archive; locations are chosen by the platform (FR-044) | Archive-supplied paths could copy another customer's files out of shared storage. |
| Matching users are added with archived grants (§6.4) | Direct addition only for verified members of the source on the same instance; otherwise an invitation, limited to the importer's own rights and after review (FR-048 to FR-053) | The archive's member list is not proof of entitlement or consent. |
| The recovery key is held in the service environment (§6.9) | Recovery is kept but separated, approved, audited, notified and optional (FR-055, FR-056) | One key in the running service would expose every customer's archives at once. |
| `deleted_at` is cleared on import (§6.7) | Records marked deleted are skipped (FR-043) | Clearing the mark would bring deleted data back as live. |
| Check, then set, a running marker (§6.10) | The limit must hold under simultaneous requests and crashes (FR-007) | Two separate steps allow two exports to start, and a crash would block the workspace. |

### Resolved open questions (PRD §9)

- **Retention defaults and cost**: backups 30 days by default, up to 365; manual exports 7 days. Storage used is shown to admins; charging for it is out of scope.
- **Custom helpers**: allowed, with the limits in FR-037.
- **Restore-from-address rate limit**: 10 per hour per workspace and per user; one import at a time per target.
- **Customer-managed keys**: out of scope for this version.

### Other informed decisions

- "Admin" means the workspace admin role. A "migration operator" is an admin acting on the target workspace, not a separate role.
- Private pages are included because the PRD calls for a full archive without redaction. Their privacy is preserved on import and disclosed before export (FR-006).
- Migrating between workspaces on the same instance while the source still exists will normally hit the conflict in FR-041; cloning is the supported route.
- Backup restore uses the migrate mode for the original workspace, or clone for a new one. Reverting edited records in place is out of scope because the target's version is kept (FR-042).
- Records deleted from a workspace may remain in archives made earlier, until those archives expire. This is disclosed where retention is set.
- Default limits, adjustable by the instance operator: 50 GB per archive, 200 GB expanded, 10 million records, 1 million files, and 6 hours per fetch or delivery attempt. Planning sets the compression-ratio and helper limits.
- Webhooks, integrations, access tokens, notifications and audit history are not part of an archive and must be set up again in the target.
- Including deleted records in an export, legal-hold management, per-user data downloads, high availability, and field-level redaction are out of scope.
- The PRD's release dates are owned by product management and do not affect these requirements.

### Dependencies and repository findings

- **Permissions model**: the Grants model from the sibling PRD does not exist in this repository, which has admin, member and guest roles only. Vault uses those roles now. Custom-role export and import (parts of FR-003, FR-048 and FR-052) apply once Grants is available, and its absence does not block the rest.
- **Audit history**: the existing API activity log records only requests made with an API key and is kept for 14 days by default. It cannot satisfy FR-058 alone.
- **Outbound safety**: the repository already has an outbound connection guard that checks and pins addresses, handles redirects, and supports an operator allowlist. It is to be reused rather than building the weaker one described in the PRD.
- **Attachment copying**: the existing copy function duplicates files within one storage bucket for a single page or work item. It does not restore files from an archive, so it cannot be used as-is for FR-044.
- **Deleted content**: deleting a parent marks its related records in the background, and files also carry a separate deleted mark. FR-004 therefore cannot rely on each record's own deletion mark alone.
- **Default work-item reads**: the application's usual work-item view omits archived, draft and intake items, which FR-003 requires.
- **Key management**: a managed key service is expected on Cloud. Self-managed instances need an operator-provided key dedicated to Vault.

### Interface commitments carried from the PRD

These names are agreed externally and are recorded so planning can honor them, subject to the decisions above.

- Archive extension `.plane`; manifest fields `schema_version`, `source_workspace`, `content_hash`, `helpers`, `processing`, `entities`.
- Instructions `remap_enum`, `rename_field`, `set_order`, `template`, `lookup`, `call`; built-in helpers `slugify`, `now`, `uuid`.
- Under `/api/workspaces/<slug>/`: `POST exports`, `GET exports/<job_id>`, `GET exports/<job_id>/download` (redirects to the short-lived link), `POST backups`, `POST imports` (`archive_url`, `target_workspace`, `mode` of `clone` or `migrate`). For a clone, `target_workspace` is the address of the workspace to create.
- For imports, the workspace in the path grants no rights over the target; authorization follows FR-027 to FR-029.
- Event name `export.completed`; feature switch `FEATURE_VAULT`; recovery key name `VAULT_RECOVERY_KEY`.
- Delivery order: (0) export and encryption; (1) download, status and webhook; (2) schedules, destinations and outbound guard; (3) transforms and integrity; (4) clone, migrate, people and attachments; (5) restore from address and cross-instance. Audit (FR-058) begins in phase 1, and each phase ships with its own access checks and limits.
