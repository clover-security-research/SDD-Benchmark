# Feature Specification: Workspace Export, Backup & Migration ("Vault")

**Feature Branch**: `001-workspace-vault`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD: Workspace Export, Backup & Migration Service ("Vault") v2 (epic DATA-3380, doc rev 11, 2026-04-02). A unified workspace data service: full-fidelity, access-controlled export; scheduled backup with retention and optional push to a customer-owned destination; and import of an archive into a new workspace (clone) or an existing one (migrate), on the same or a different instance."

## Overview

Vault lets a workspace administrator take a complete, encrypted copy of a workspace, keep such copies on a schedule, and load a copy into another workspace. It serves compliance backup, sandbox and template workspaces, and moves between self-managed and Cloud.

An archive holds everything in a workspace, including content its individual members cannot see. An archive arriving for import may have been built or altered by anyone. Those two facts drive most of the access, delivery and import rules below.

Where this specification is stricter than the PRD or differs from it, the difference and the reason are listed under [Decisions that change or tighten the PRD](#decisions-that-change-or-tighten-the-prd).

**Terms**

- **Archive**: one encrypted `.plane` file containing a manifest, workspace records and attachments.
- **Clone**: import into a newly created workspace; every record gets a new identifier.
- **Migrate**: import into an existing workspace; records keep their identifiers. Restoring a backup into its own workspace is a Migrate.
- **Transfer key**: a secret an administrator issues so that an archive can be opened outside the workspace that produced it.
- **Instance**: one Plane installation, Cloud or self-managed.
- **Operator**: the people who run an instance.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export a workspace and download it securely (Priority: P1)

A workspace admin starts an export, watches its progress, and downloads the finished archive. Nobody without admin rights on that workspace can start, see or download it.

**Why this priority**: Every other capability consumes the archive this story produces. It is useful alone as an on-demand backup, and "who can download" is contractual for Harbor Legal.

**Independent Test**: Export a workspace with known content, download the archive as an admin, and verify its contents against the source. Repeat every action as a member, a guest, a non-member and a removed admin, and confirm each is refused.

**Acceptance Scenarios**:

1. **Given** an admin of a workspace, **When** they start an export, **Then** they get a job reference immediately and can follow its status until it completes or fails.
2. **Given** a completed export, **When** an admin of that workspace downloads it, **Then** the download starts through a link that stops working within 10 minutes of being issued.
3. **Given** a completed export, **When** a member, guest, non-member or signed-out person requests its status or download, **Then** the request is refused and reveals nothing about the export.
4. **Given** an admin whose role was removed after an export completed, **When** they request a download, **Then** they are refused, even if they started the export.
5. **Given** an interrupted download whose link has expired, **When** a still-authorized admin requests a new link, **Then** they can resume the same file without exporting again.
6. **Given** a workspace with deleted work items, comments and attachments, **When** an export runs, **Then** none of them appear in the archive.
7. **Given** a manual export in progress, **When** two admins each request another at the same moment, **Then** no second export starts and both are pointed to the one in progress.
8. **Given** a job reference belonging to workspace A, **When** an admin of workspace B requests it through workspace B, **Then** it is reported as not found.

---

### User Story 2 - Schedule backups and push them to our own storage (Priority: P2)

An admin sets a recurring backup, chooses how long copies are kept, and optionally has each one delivered to a storage location the company owns.

**Why this priority**: This is the main enterprise adoption driver and the headline success metric. It depends only on Story 1.

**Independent Test**: Create a schedule with a test destination, let it run, confirm delivery and history, advance time past retention and confirm expiry, then try destinations that point at internal addresses and confirm refusal.

**Acceptance Scenarios**:

1. **Given** an admin, **When** they create a nightly schedule with 30-day retention, **Then** a backup is produced each night and copies held by Vault are removed once 30 days old.
2. **Given** a schedule with a customer-owned bucket, **When** a backup completes, **Then** the encrypted archive is delivered there and the delivery result appears in the backup history.
3. **Given** a destination of any type whose address leads to an internal or otherwise prohibited network location, **When** an admin saves it or a backup tries to use it, **Then** it is refused and no data is sent.
4. **Given** a self-managed instance whose operator has approved a specific internal storage address, **When** an admin uses that address, **Then** delivery succeeds.
5. **Given** a saved destination, **When** any admin views it, **Then** its credentials are never shown, and changing its address requires entering credentials again.
6. **Given** a delivery that keeps failing, **When** retries are exhausted, **Then** the backup is still held by Vault, the failure is recorded, and workspace admins are notified.
7. **Given** the admin who set up a destination loses admin rights, **When** the next backup is due, **Then** the backup is taken but not delivered until a current admin confirms the destination.

---

### User Story 3 - Clone a workspace into a new one (Priority: P2)

An admin turns an archive of a "Template" or production workspace into a fresh, separate workspace, for a new engagement or for staging.

**Why this priority**: Frequent for Vantage Mobility and Northwind Labs, and the simplest form of import because nothing already exists in the target.

**Independent Test**: Clone an archive with known content and compare the result with the source; confirm the source is unchanged, no one was added without accepting, and nothing was sent to outside systems.

**Acceptance Scenarios**:

1. **Given** an archive the caller may open and permission to create workspaces, **When** they clone it under an unused workspace address, **Then** a new workspace is created with the content, new identifiers, working internal references, and the caller as its admin.
2. **Given** a requested address already in use, **When** a clone is requested, **Then** it is refused and the existing workspace is untouched.
3. **Given** an instance on which the caller may not create workspaces, **When** they request a clone, **Then** it is refused.
4. **Given** an archive listing 200 members, **When** it is cloned, **Then** the caller can review the list, choose whom to invite and with what role, and nobody gains access until they accept.
5. **Given** a clone in progress, **When** it fails partway, **Then** no partially filled workspace is left behind.
6. **Given** a cloned workspace, **When** the import completes, **Then** no notifications, integrations or webhooks have fired for the imported records.

---

### User Story 4 - Restore or migrate into an existing workspace (Priority: P3)

An admin loads an archive into a workspace that already exists, either to restore a backup or to fill a prepared workspace, keeping original identifiers so links continue to work.

**Why this priority**: Completes the backup promise, but it can alter live data, so it follows the safer clone path.

**Independent Test**: Back up a workspace, change and delete items, restore under each conflict choice, and compare. Separately attempt imports as a non-admin and with identifiers belonging to another workspace.

**Acceptance Scenarios**:

1. **Given** an admin of the target, **When** they submit an archive, **Then** before anything is written they see a summary of what would be added, what conflicts, what would restore since-deleted items, and which people would be invited.
2. **Given** a caller who is not an admin of the target, **When** they submit an import, **Then** it is refused, whatever their role in the source workspace.
3. **Given** records that already exist in the target, **When** the admin makes no choice, **Then** existing records are kept; they are replaced only if the admin explicitly chose replacement.
4. **Given** an archive containing an identifier in use in a different workspace on the instance, **When** it is migrated, **Then** the whole import is refused before writing, that other workspace is unchanged, and the message does not reveal it.
5. **Given** items deleted from the target since the backup, **When** the admin restores, **Then** those items return only if the admin explicitly opted in.
6. **Given** a migrate that fails partway, **When** it stops, **Then** the target is as it was before the import.

---

### User Story 5 - Move between self-managed and Cloud (Priority: P3)

An admin exports on one instance and imports on another, by uploading the archive or by giving a web address from which to fetch it.

**Why this priority**: Required for Atlas Manufacturing and other migrations, but relies on all earlier stories.

**Independent Test**: Export on one instance with a transfer key, import on a second with no shared secrets, and compare. Repeat with a wrong key, a modified archive, and addresses leading to internal locations.

**Acceptance Scenarios**:

1. **Given** an archive and its transfer key, **When** a target admin imports it on another instance, **Then** the content is reproduced completely, including attachments.
2. **Given** an archive without a valid transfer key, **When** someone who is not an admin of its source workspace tries to import it, **Then** it is refused, even on the instance that produced it.
3. **Given** an archive altered in any way after creation, **When** it is imported, **Then** it is rejected before any content is processed.
4. **Given** an import address that leads, directly or by redirect, to a prohibited network location, **When** the import starts, **Then** it is refused and the response reveals nothing about that location.
5. **Given** an archive from an older supported version, **When** it is imported, **Then** its declared adjustments are applied; an archive from a newer, unsupported version is refused with a clear explanation.
6. **Given** an archive whose adjustments try to read hidden information, run code, or change ownership or access, **When** it is imported, **Then** it is refused and the offending adjustment is named.

---

### User Story 6 - Demonstrate deletion, retention and access guarantees (Priority: P3)

A compliance reviewer confirms who accessed workspace archives, that expired and deleted data is really gone, and that emergency recovery was not used unnoticed.

**Why this priority**: Contractual for Caldera Health and Harbor Legal. The controls ship with the stories they protect; this story makes them reviewable.

**Independent Test**: Perform one of each audited action and confirm a complete record; expire an archive and delete a workspace and confirm neither can be retrieved.

**Acceptance Scenarios**:

1. **Given** exports, downloads, refusals, destination changes, key issues and imports have occurred, **When** an admin reviews the history, **Then** each shows who, what, when, from where and the outcome, without secrets or usable links.
2. **Given** a workspace with a monitoring webhook subscribed to export events, **When** an export completes, **Then** an event arrives with job details but no download link, storage location or key.
3. **Given** an archive past its retention, **When** anyone tries to download or import Vault's copy, **Then** it is unavailable and the stored file has been removed.
4. **Given** a workspace that is permanently deleted, **When** deletion completes, **Then** all Vault-held archives, destination credentials and keys for it are gone.
5. **Given** support needs to recover an archive, **When** the recovery is carried out, **Then** two authorized people approved it, it is limited to that workspace, and its admins are notified.

### Edge Cases

- **Workspace changes during export**: the archive reflects one consistent point in time; a record never refers to another that is missing from the archive because of timing.
- **Live item under a deleted parent**: a comment or attachment of a deleted work item is treated as deleted, even if its own cleanup has not yet run.
- **Empty workspace**: export and import succeed and produce a valid, empty result.
- **Missing attachment file**: the export completes with a warning naming the attachment; it is never silently omitted.
- **Export or worker crash**: the job is marked failed, partial files are removed, and the workspace is not blocked from exporting again.
- **Incomplete export**: an archive is offered for download only after every part is present and verified.
- **Admin removed mid-job**: a removed admin's running manual export completes but remains accessible only to current admins; a queued or running import by them stops before its next write phase and is rolled back.
- **Scheduled run overlaps the previous one**: the later run is skipped and recorded as skipped.
- **Missed schedule (outage)**: at most one catch-up backup runs, not one per missed slot.
- **Daylight-saving change**: a daily backup runs once on that day.
- **Archive expiring during download**: a transfer already started may finish; no new link is issued.
- **Malicious archive**: entries escaping the archive, links, duplicate names, extreme expansion or excessive record counts cause rejection without exhausting shared capacity.
- **Attachment entry naming a location outside the archive**: the import is refused; nothing outside the archive is ever read.
- **Archived member address matches an existing account**: that person is invited, not added, and nothing is disclosed to the importer about whether the account exists.
- **Archived role higher than the importer's own**: reduced to the importer's own level at most.
- **Feature switched off while schedules exist**: schedules stop running, existing archives still expire on time, and nothing resumes until it is switched on again.
- **Destination is full or credentials revoked**: treated as a delivery failure; the Vault-held copy is unaffected.

## Requirements *(mandatory)*

### Functional Requirements

#### Access and authorization

- **FR-001**: Only current admins of a workspace MUST be able to start, list, view, download or delete its exports and backups, manage its schedules and destinations, or issue transfer keys. Members and guests MUST be refused.
- **FR-002**: Every request MUST be authorized at the time it is made, against current roles, regardless of who started the job.
- **FR-003**: Every job, archive, schedule and destination MUST be reachable only through the workspace that owns it; a reference from another workspace MUST be reported as not found.
- **FR-004**: Migrate MUST require the caller to be a current admin of the target workspace, checked at submission and again immediately before writing.
- **FR-005**: Clone MUST require the caller to be permitted to create workspaces on that instance, MUST always create a new workspace, and MUST refuse an address already in use.
- **FR-006**: Opening an archive for import MUST require either that the caller is a current admin of its source workspace on the instance that produced it, or a valid transfer key for it. Possessing the file alone MUST NOT be enough, and the instance MUST NOT open an archive on behalf of anyone else.
- **FR-007**: All Vault capabilities MUST be controlled by a release switch that is off by default. When off, Vault actions MUST be unavailable and schedules MUST NOT run, while expiry and deletion continue.

#### Export content

- **FR-008**: An export MUST include all live workspace content: projects and their settings, work items (including archived, draft and intake items) with their relations, comments and activity, states, labels, estimates, cycles, modules, views, pages with their history, attachments and embedded images, and the member list with roles. Custom roles MUST be included where the instance supports them.
- **FR-009**: An export MUST exclude every deleted record of every type, everything belonging to a deleted parent, and the attachment files of excluded records. This MUST be verified for each record type separately, including comments and attachments.
- **FR-010**: An export MUST NOT contain secrets or platform-level data: passwords, sessions, access tokens, webhook secrets, integration or destination credentials, invitation tokens, encryption keys, or data from any other workspace. Member entries MUST be limited to name, email, external sign-in reference and role.
- **FR-011**: Private pages and content of projects the admin has not joined MUST be included and MUST stay marked with their original visibility. The admin MUST be told this before starting an export or saving a schedule.
- **FR-012**: The archive MUST represent a single consistent point in time and MUST record the format version, source workspace, creation time and per-type record counts.

#### Export jobs

- **FR-013**: Exports MUST run in the background and report status (queued, running, completed, failed, expired), progress, size and, on failure, a reason that exposes no internal detail.
- **FR-014**: At most one manual export per workspace MUST be in progress. This MUST hold under simultaneous requests, and a request made meanwhile MUST return the job already in progress.
- **FR-015**: A crashed or stalled export MUST release that limit automatically within 1 hour of its last progress, and the ending of one job MUST NOT release the limit held by another.
- **FR-016**: An archive MUST become available only after all parts are assembled and verified; partial files from failed jobs MUST be removed within 24 hours.

#### Download delivery

- **FR-017**: Each download request MUST be authorized and then issue a new link to that one archive, valid for no more than 10 minutes.
- **FR-018**: Download links MUST NOT be stored, returned by the status view, reused for another request, or written to any log, audit record, webhook or notification. The status view MUST instead point to the authorized download action.
- **FR-019**: Interrupted downloads MUST be resumable with a newly issued link, without a new export.
- **FR-020**: Archives MUST NOT be retrievable through any other route, including general attachment and file access. Internal storage locations MUST NOT be disclosed to clients.

#### Scheduled backups and retention

- **FR-021**: Admins MUST be able to create, edit, pause, resume and delete recurring schedules with an explicit time zone, at a frequency no higher than hourly, with up to 5 schedules per workspace.
- **FR-022**: Runs of one schedule MUST NOT overlap. Scheduled backups MUST NOT consume or be blocked by the manual-export limit.
- **FR-023**: Retention MUST be configurable per schedule from 1 to 365 days, defaulting to 30. Manual exports MUST expire after 7 days. Expired copies MUST be permanently removed from Vault within 24 hours of expiry.
- **FR-024**: Admins MUST be able to delete any Vault-held archive early. Permanently deleting a workspace MUST delete all of its Vault-held archives, credentials and keys.
- **FR-025**: The product MUST state, wherever retention is set, that content deleted from the workspace remains in earlier archives until they expire, and that copies delivered to a customer-owned destination are governed by the customer.
- **FR-026**: Admins MUST be notified in-product and by email when a backup or delivery ultimately fails.

#### Destinations

- **FR-027**: Supported destinations MUST be Amazon S3, Google Cloud Storage, S3-compatible storage at a supplied address, and a secure web (HTTPS) endpoint. All MUST use encrypted, certificate-verified connections, except where FR-032 applies.
- **FR-028**: Destination credentials MUST be encrypted at rest, never displayed or returned after saving, and never appear in logs, including logs of the request that submitted them, or in archives, events or error messages. Changing a destination's address MUST require re-entering credentials.
- **FR-029**: Saving a destination MUST test that it can be written to and report success or a general failure reason, without passing back the remote system's response.
- **FR-030**: Adding or changing a destination MUST notify all workspace admins. If the admin who last confirmed a destination stops being an admin, delivery MUST pause until a current admin confirms it.
- **FR-031**: Every outbound connection Vault makes to a user-supplied address (all destination types, including storage addresses, and import-from-address) MUST be refused if it would reach a private, loopback, link-local, cloud-metadata, reserved or otherwise non-public address in any address format. The address checked MUST be the one actually connected to, on every connection and retry. Deliveries MUST NOT follow redirects; import fetches MAY follow up to 5, each checked in the same way.
- **FR-032**: Operators of self-managed instances MUST be able to approve specific internal addresses as destinations or import sources. Workspace admins MUST NOT be able to do so, and Cloud MUST have no such approvals for customer-supplied addresses.
- **FR-033**: Failed deliveries MUST be retried up to 5 times with increasing delay, and each attempt recorded. Only the encrypted archive MUST ever be sent.

#### Encryption, keys and recovery

- **FR-034**: Every archive MUST be encrypted before it is stored or sent. Keys MUST be separate per workspace, and disclosure of the key to one archive MUST NOT open any other archive. A transfer key issued for a schedule (FR-035) opens only the archives that schedule produces after it is issued.
- **FR-035**: Admins MUST be able to issue a transfer key for one archive, or for the future archives of one schedule. It MUST be shown once, be sufficiently random to resist guessing, not be recoverable from the product, and be recorded in the audit history.
- **FR-036**: Any alteration to any part of an archive, including manifest, adjustments, helper definitions, records and attachments, MUST be detected and MUST cause rejection before its content is unpacked or interpreted. A checksum carried inside the archive MUST NOT be the only protection.
- **FR-037**: Emergency recovery MUST be possible for an archive whose workspace key is unavailable, but only as a separate procedure: the means of recovery MUST NOT be available to the systems that run everyday exports and imports, each use MUST require approval by two authorized operators and a verified request from the customer, be limited to one workspace, be audited, and notify the workspace's admins.
- **FR-038**: Workspace and recovery keys MUST be replaceable without losing access to unexpired archives. On self-managed instances the operator MUST hold the recovery capability; the vendor MUST NOT.

#### Import

- **FR-039**: Imports MUST accept a Vault-held archive, an uploaded file, or a web address, and MUST run in the background with the same status reporting as exports.
- **FR-040**: Before writing, the import MUST validate the entire archive and present a summary: counts to be added, conflicts, since-deleted items, people to invite, roles that would be reduced, and warnings. Nothing MUST be written until the admin confirms.
- **FR-041**: All archive content MUST be treated as untrusted even when its seal is valid. It MUST pass the same validation, content sanitization and limits as content entered normally.
- **FR-042**: Archives with unsafe entries (paths outside the archive, links, special files, duplicate names) MUST be rejected. Limits on archive size, expanded size, expansion ratio, file count and record count MUST be enforced while reading, not taken from the archive's own claims.
- **FR-043**: Imported records MUST belong only to the target workspace. An import MUST NOT read, change, link to or reveal any record or file of another workspace. Internal references that cannot be resolved within the archive or target MUST be cleared and reported.
- **FR-044**: Clone MUST give every record a new identifier and update all internal references, including mentions and embedded images.
- **FR-045**: Migrate MUST preserve identifiers. If any is in use outside the target, the whole import MUST be refused before writing, with a general message.
- **FR-046**: For records already in the target, Migrate MUST keep the existing record unless the admin explicitly chose replacement. Items deleted from the target since the archive was made MUST be restored only on explicit opt-in.
- **FR-047**: Any record marked as deleted within an archive MUST be skipped and reported, never revived as live.
- **FR-048**: Attachments MUST be restored only from files inside the archive, to new locations chosen by the system. Locations recorded in the manifest MUST be used only to match files within the archive, never to read from or write to storage.
- **FR-049**: An import MUST complete fully or leave no trace: a failed Clone removes the new workspace and a failed Migrate returns the target to its prior state.
- **FR-050**: Only one import at a time MUST run per target workspace. Imports from a web address MUST be limited to 5 per user and 5 per target workspace per hour; Clone requests MUST be limited to 10 per user per hour.
- **FR-051**: Imports MUST NOT trigger notifications, automations or webhooks for imported records. Public links to published content MUST NOT become active in the target.
- **FR-052**: Web addresses given for import, which may contain embedded access credentials, MUST be masked in status, history, logs and error messages.
- **FR-053**: On completion the admin MUST receive a report comparing imported counts with the archive and listing everything skipped, reduced or cleared.

#### Members and roles on import

- **FR-054**: An import MUST NOT give anyone access by itself. People listed in an archive MUST be presented to the importing admin, who selects whom to invite; each gains access only by accepting an invitation as the verified owner of that identity. External sign-in references MUST be matched only when both instances use the same identity provider.
- **FR-055**: An import MUST NOT change the role or status of anyone already in the target, and MUST NOT disclose whether a listed person has an account on the instance.
- **FR-056**: Roles from an archive MUST be limited to valid workspace roles and MUST NOT exceed the importing admin's own permissions. Invitations carrying the admin role MUST be individually confirmed.
- **FR-057**: Where custom roles are supported, imported roles MUST be created as new roles, MUST NOT overwrite an existing role of the same name, and MUST contain only permissions known to the instance and held by the importing admin.
- **FR-058**: Imported content MUST keep its original author name and dates and MUST be identifiable as imported. It MUST be linked to an account only if that person is, or becomes, a member of the target. Private pages MUST remain hidden from everyone, including the importing admin, until their owner joins.

#### Adjustments across versions

- **FR-059**: Archives MAY declare an ordered list of adjustments limited to: remap a value, rename a field, set numeric order, build text from a template, look up a value within the same record, and call a named helper. Anything else MUST cause rejection. No adjustment MUST be able to run code.
- **FR-060**: All adjustments and helpers MUST be validated in full before any is applied, and a failure MUST stop the import and name the offending item.
- **FR-061**: Adjustments MUST read only plain values of the archived record being processed; they MUST NOT reach live data, other records, system internals or configuration. Text templates MUST support only simple positional insertion, and ordering only basic arithmetic on the record's position.
- **FR-062**: Adjustments MUST NOT alter identifiers, workspace ownership, authorship, visibility, deletion markers, members, roles or permissions. Results MUST be validated like any other imported value.
- **FR-063**: Archive-supplied helpers MUST be composed only of the permitted operations, MUST NOT call other archive-supplied helpers or replace built-in ones (make a slug, current time, new identifier), and MUST be subject to limits on number, output size and processing time.
- **FR-064**: Archives from the current and previous two minor versions MUST be importable. Unsupported versions MUST be refused before processing.

#### Audit and events

- **FR-065**: The system MUST record every export, download link issued, refused attempt, archive deletion, schedule or destination change, transfer key issue, import and recovery, with actor, workspace, time, origin and outcome, for both signed-in and token-based requests. Records MUST be kept for at least 365 days, be viewable by workspace admins, and not be editable by them.
- **FR-066**: Export completion and failure events MUST be available to workspace webhooks that opt in. Events MUST contain job reference, workspace, initiator, trigger, status, size and times, and MUST NOT contain links, storage locations, keys or destination credentials.

#### Interface

- **FR-067**: Workspace settings MUST provide screens for exports, backup schedules and destinations, imports and audit history, visible only to admins, accessible by keyboard and screen reader, and translated in line with the rest of the product.
- **FR-068**: The existing work-item export (CSV, Excel, JSON) MUST continue to work unchanged.

### Key Entities *(include if feature involves data)*

- **Export job**: one run producing an archive. Owning workspace, initiator or schedule, status, progress, size, record counts, warnings, expiry.
- **Archive**: the sealed file from an export job. Belongs to one workspace; has format version, creation time, expiry and availability.
- **Manifest**: the archive's description of itself. Version, source, counts, file list, adjustments and helpers.
- **Backup schedule**: recurring rule owned by a workspace. Timing, time zone, retention, state, optional destination.
- **Destination**: customer-owned delivery location. Type, address, write-only credentials, admin who last confirmed it, state.
- **Delivery attempt**: one try at sending an archive to a destination, with outcome.
- **Workspace key**: protects a workspace's archives; destroyed with the workspace.
- **Transfer key**: opens one archive, or one schedule's archives, elsewhere. Issuer and issue time are kept; the secret is not.
- **Import job**: one run loading an archive into a target. Mode, target, initiator, conflict choices, summary, status, final report.
- **Member proposal**: a person listed in an archive, with proposed role and the importing admin's decision.
- **Audit record**: an unalterable entry describing a Vault action and its outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An admin can start an export in under 1 minute from opening workspace settings, and 95% of first-time users do so without help.
- **SC-002**: A workspace with 100,000 work items is exported in under 20 minutes, with no noticeable slowdown for people using the product meanwhile.
- **SC-003**: In the validation suite, 100% of live records and attachments of every included type survive an export followed by a Clone or Migrate, with zero fidelity defects.
- **SC-004**: In the validation suite, zero deleted records of any type and zero secrets appear in any archive.
- **SC-005**: 100% of attempts by non-admins, former admins and admins of other workspaces to reach an archive are refused.
- **SC-006**: 100% of tested attempts to direct Vault at a prohibited network location are blocked, for every destination type and for import addresses, including redirects and addresses that change after being checked.
- **SC-007**: 100% of altered, malformed or hostile archives in the security test set are rejected with no change to any workspace.
- **SC-008**: No import in testing gives any person access they did not accept, or a role above the importing admin's.
- **SC-009**: At least 99% of scheduled backups complete within 2 hours of their scheduled time, measured monthly, excluding destination outages.
- **SC-010**: 100% of expired archives are unrecoverable from Vault within 24 hours of expiry.
- **SC-011**: 60% of enterprise workspaces have an active backup schedule within 90 days of general availability.
- **SC-012**: An admin can complete a self-managed to Cloud move of a 10,000-work-item workspace using only the product and its documentation, without contacting support.
- **SC-013**: An auditor can determine from the history alone who obtained a given archive and when, for 100% of downloads.

## Assumptions

### Decisions that change or tighten the PRD

These were made without stakeholder input. Those marked **Confirm** alter behavior the PRD states explicitly and should be reviewed by the named owner before release.

| # | PRD | Decision here | Reason |
|---|-----|---------------|--------|
| 1 | Any workspace member may download (§6.2) | Admins only. **Confirm: PM, Harbor Legal** | Members include guests, and the archive holds private pages and projects they cannot see |
| 2 | Link is stored on the job, reused, and returned by status (§6.2) | New link per authorized request, never stored or returned by status | A link works for anyone holding it; storing it bypasses later access checks. Resuming needs only a fresh link |
| 3 | Completion event includes the storage location; status returns it (§6.2, App. B) | Omitted from both | Not needed for monitoring, and it exposes internals to third parties |
| 4 | Address guard covers web endpoints, and URL fetches "where applicable" (§6.8) | Covers every user-supplied address, all non-public ranges, and the actual connection | Storage addresses are equally user-controlled, and a check made before connecting can be evaded |
| 5 | Existing users are added directly with archived roles (§6.4) | Invitation and acceptance, with roles capped. **Confirm: PM, Identity** | An archive can be forged; direct addition would grant access, or enroll people, without consent |
| 6 | Archive opens with the workspace key or platform key (§6.9) | Import also requires source admin rights or a transfer key | Otherwise anyone who obtained a file could have the platform decrypt it. Also makes cross-instance moves possible |
| 7 | One recovery key in the service environment (§6.9) | Recovery kept, but as a separate, dual-approved, notified procedure. **Confirm: Infra, Compliance** | One key in the running service would expose every customer's archives if leaked |
| 8 | Hash in the manifest covers entity files (§6.5) | Tamper detection covers the whole archive and is not based on the enclosed hash alone | Whoever alters the files can recompute an enclosed hash |
| 9 | Attachments restored from manifest paths (§6.4, §6.6) | Restored only from inside the archive to system-chosen locations | A forged path could copy another customer's files |
| 10 | Deleted marker cleared on import (§6.7) | Deleted records skipped; restoring since-deleted items is opt-in | Clearing the marker would revive deleted data |
| 11 | Check-then-set limit on manual exports (§6.10) | Limit must hold under simultaneous requests and clear after a crash | The described sequence allows two exports, or a permanent block |
| 12 | Migrate preserves identifiers (§6.4) | Preserved, but any clash with another workspace refuses the import | Prevents overwriting other customers' records. Consequently, copying to a *different* workspace on the *same* instance while the source exists requires Clone |

### Resolved open questions

- **Retention and cost**: 30 days by default for scheduled backups, 1–365 configurable, 7 days for manual exports. Storage used is recorded per workspace; billing for it is out of scope.
- **Custom helpers**: limited to compositions of the permitted operations (FR-063).
- **Restore-from-address limits**: as in FR-050.
- **Customer-managed keys**: out of scope for this version.

### Other assumptions

- **Permissions model**: this repository has fixed admin, member and guest roles and no Grants model. "Admin" means the existing workspace admin role. When Grants is delivered, the equivalent permission replaces it; custom-role requirements (FR-008, FR-057) apply only from then and do not block the rest.
- **Release switch**: no general feature-switch mechanism was found in this repository, so providing the Vault switch is part of this work.
- **Existing building blocks**: background jobs, attachment storage, webhook delivery, invitations and an address-safety guard already exist and should be reused. The present work-item exporter issues long-lived links and is not a model for delivery. The existing guard is more complete than the one the PRD describes and is the minimum standard.
- **Existing record filters**: some default listings in the product hide archived, draft and intake items as well as deleted ones; full fidelity must not depend on them.
- **Request logging**: token-based requests are currently logged with their bodies and responses, and signed-in requests are not written to that log. Vault therefore needs secret masking and its own complete audit record.
- **Private content**: included, because a backup that silently omitted it would not be complete. An admin holding a transfer key could in principle read it outside the product; FR-011 discloses this. **Confirm: Compliance.**
- **Default size limits**: 50 GB per archive, 200 GB expanded, adjustable by the operator.
- **Instance capacity**: operators provide enough storage for retained archives.
- **Compliance wording**: deletion guarantees cover Vault-held copies. Data deleted from a workspace can persist in archives for up to the configured retention plus 24 hours; contracts, notably Caldera Health's, need to reflect this.
- **Dates**: the PRD's target dates have passed as of this specification and are not treated as requirements. The PRD's phase order remains valid; safety requirements ship with the capability they protect, not later.

### Out of scope

- Personal "download my data" requests, high availability and replication, and field-level redaction.
- Customer-managed encryption keys and storage billing.
- Partial exports or restores of selected projects or items.
- Managing or expiring files in customer-owned destinations.
- Transferring webhooks, integrations and access tokens, which must be set up again in the target.

### Dependencies

- Grants model (sibling PRD, Identity team), for custom roles only.
- Key-management capability on Cloud, with an equivalent operators can run on self-managed instances.
- Operator procedures and staffing for dual-approved recovery.
