# Feature Specification: Scheduled Backups

**Feature Branch**: `001-scheduled-backups`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Product requirements document “Scheduled Backups,” Draft v0.5 (7 December 2026)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect storage and schedule backups (Priority: P1)

A workspace admin or an eligible collection manager connects an object storage destination they control, verifies that Outline can use it, and schedules automatic backups for selected collections. Admins can schedule the whole workspace. Runs keep a chosen number of recent archives and include attachments by default.

**Why this priority**: Automatic off-site copies are the core feature and deliver ongoing protection without relying on a person to export data manually.

**Independent Test**: Connect a test destination, schedule a backup of a collection, trigger or wait for a run, and confirm an archive appears with the selected collection’s content and attachments.

**Acceptance Scenarios**:

1. **Given** a workspace with backups enabled and a user allowed to set them up, **When** they enter destination details and check the connection, **Then** they see the result of each connection check and can save a usable destination.
2. **Given** a destination and one or more collections the user can manage, **When** the user creates a schedule, **Then** they can choose its frequency, local workspace time, retention count, attachment inclusion, and destination.
3. **Given** an admin creating a schedule with no collections selected, **When** the schedule runs, **Then** it includes all workspace collections, including private collections, and excludes personal collections.
4. **Given** a due, active schedule, **When** a backup runs, **Then** it captures the current contents of its selected scope and records the outcome, time, duration, archive location, and size.
5. **Given** a schedule that has reached its retention limit, **When** a newer run succeeds, **Then** only the oldest excess archives in that schedule’s own folder are removed.

---

### User Story 2 - Maintain shared schedules and monitor runs (Priority: P2)

Admins and collection managers of at least one collection in a schedule can maintain that shared schedule, start a run, and review its history. Members, viewers, and guests can see when a collection in a schedule was last backed up.

**Why this priority**: Shared ownership prevents schedules from depending on one employee, while history and status give teams confidence that backups are running.

**Independent Test**: Create a multi-collection schedule, then verify a second manager of one included collection can edit and run it, see its history, and that another authorized user receives status after a run.

**Acceptance Scenarios**:

1. **Given** a schedule containing a collection managed by the user, **When** the user edits, pauses, resumes, runs, or deletes the schedule, **Then** the change is applied and other users with access see the updated schedule.
2. **Given** a schedule already has a run in progress, **When** another run is requested, **Then** no second run starts and the requester is told it was ignored.
3. **Given** a scheduled collection, **When** a member, viewer, or guest opens its overview, **Then** they can see the last successful backup time and cannot access backup settings or archives solely by being able to see that status.
4. **Given** a schedule has failed three consecutive runs, **When** the third failure is recorded, **Then** its creator and workspace admins are notified in the application and by email.
5. **Given** a run has completed or failed, **When** a user with schedule access opens run history, **Then** the result is available for 90 days, including a provider error for failures.

---

### User Story 3 - Restore a collection without breaking references (Priority: P1)

An admin or collection manager restores an archive from connected storage, or uploads an export archive. They can restore it as a new collection or restore its pages into an existing collection. In-place restoration recovers deleted pages under their original identities and updates existing pages while preserving links and references.

**Why this priority**: Recovery that preserves page identity and references addresses the most damaging current restore failure and is essential to a trustworthy backup feature.

**Independent Test**: Back up a collection, delete or edit pages, then restore in place and verify deleted pages return with their original URLs, changed pages have recoverable prior versions, and pages created after the archive remain.

**Acceptance Scenarios**:

1. **Given** a user with restore access, **When** they browse a destination’s archives or upload a JSON export, **Then** they can identify available archives by time and relevant collection or schedule information.
2. **Given** a valid archive and permission to create collections, **When** the user restores as a new collection, **Then** a new collection is created using the existing import behavior.
3. **Given** a valid archive and permission to manage the target collection, **When** the user restores in place, **Then** matching pages are restored or updated with their original IDs and URLs, edited pages receive a new recoverable version, and pages created since the archive are left unchanged.
4. **Given** pages are referenced by links, mentions, stars, or bookmarks, **When** those pages are restored in place, **Then** those references continue to point to the restored pages.
5. **Given** an archive with attachments, **When** it is restored, **Then** available existing attachments are reused and missing attachments are restored and linked to the appropriate pages.
6. **Given** an archive has an invalid signature or a file hash mismatch, **When** restore validation runs, **Then** restore stops with a clear integrity error and makes no changes.
7. **Given** an archive has no integrity manifest, **When** a user browses or restores it, **Then** it is identified as created outside Scheduled Backups and remains eligible for restoration.
8. **Given** a restore is underway, **When** the user checks its status, **Then** progress and a final summary are available, including a link to the resulting collection.

### Edge Cases

- A destination check may fail at any step. The user sees which step failed and the storage provider’s returned status and explanation.
- A destination is not deletable while any schedule uses it. A saved credential left blank during an edit keeps the current saved credential.
- An endpoint may use plain HTTP for customer-managed private-network storage. Destination credentials may be omitted when the server’s configured storage identity is intended.
- A paused schedule does not start a backup. A run requested while another run is active does not create overlapping work.
- A backup larger than the configured maximum fails with a clear outcome in run history.
- A collection manager can only select collections they are allowed to see and manage. Only admins can create a whole-workspace schedule.
- Restore must not change any data if archive integrity verification fails. Archives without a manifest remain restorable and are visibly distinguished.
- In-place restore leaves pages created after the archive untouched, even when restoring other pages in the same collection.
- A failed run does not remove older retained archives; retention cleanup follows a successful run.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Workspace admins MUST be able to enable or disable scheduled backups for their workspace and control whether collection managers can configure backups. The collection-manager option MUST be on by default.
- **FR-002**: Authorized users MUST be able to create workspace-scoped storage destinations with a name, provider, endpoint, region, bucket, optional prefix, path-style option, and optional access credentials. Supported providers MUST include Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage interoperability mode, MinIO, and other S3-compatible services.
- **FR-003**: Destination setup MUST allow endpoint editing, including plain HTTP endpoints, and MUST permit omitting access keys to use the server’s configured storage identity.
- **FR-004**: Users MUST be able to check a destination before saving it. The check MUST report the outcome of writing, listing, reading, and deleting a temporary object, identifying failed steps and showing the provider’s returned status and response body unchanged.
- **FR-005**: Editing a destination with an empty secret field MUST retain its existing secret. A destination MUST NOT be deletable while any schedule uses it.
- **FR-006**: Destination access MUST be workspace-scoped. Admins and eligible collection managers MUST be able to use workspace destinations; admins and the destination creator MUST be able to edit or delete a destination when it is not in use.
- **FR-007**: Users authorized to set up backups MUST be able to retrieve saved destination settings and configured credentials for infrastructure management. The interactive interface MUST mask credentials, showing only their final four characters.
- **FR-008**: Admins MUST be able to create schedules for any collections or the whole workspace. When collection managers are allowed to configure backups, they MUST be able to create schedules for collections they manage. Schedules MUST have a name, destination, optional prefix, hourly frequency or daily/weekly frequency at a chosen workspace-local time (and weekday for weekly schedules), retention count from 1 to 365, and attachment inclusion enabled by default.
- **FR-009**: Only workspace admins MUST be able to create whole-workspace schedules. Such schedules MUST include all workspace collections, including private collections, and MUST exclude personal collections.
- **FR-010**: Schedules MUST belong to the workspace and continue operating if their creator leaves, is suspended, or loses collection access. Each run MUST include the then-current contents of its scheduled scope.
- **FR-011**: Admins and users who manage at least one collection in a schedule MUST be able to edit, pause, resume, run, or delete that schedule. When editing a schedule, users MUST only be offered collections they can access.
- **FR-012**: A schedule MUST have at most one active run. A run-now request during an active run MUST be ignored and the requester informed. Cloud hourly schedules MUST only be available to Enterprise workspaces.
- **FR-013**: Successful runs MUST produce a full archive in the existing JSON export format, with an integrity manifest covering archive files and a signature that allows Outline to detect changes made after creation.
- **FR-014**: Archives MUST be stored beneath the destination prefix and schedule-specific folder, with a timestamp that identifies the run.
- **FR-015**: After a successful run, the system MUST enforce the schedule’s retention count by removing oldest excess archives only from that schedule’s own folder.
- **FR-016**: Each backup run MUST have a history entry with start time, duration, archive location, size, and outcome. Failed outcomes MUST include the provider’s error. History MUST be retained for 90 days.
- **FR-017**: After three consecutive failures, the schedule creator and workspace admins MUST receive an email and an in-app notification.
- **FR-018**: Users with permission to restore MUST be able to browse archives in a destination, newest first, and upload a JSON export archive for restoration. Archives without an integrity manifest MUST be marked as created outside Scheduled Backups.
- **FR-019**: Users with permission to create collections MUST be able to restore an archive as a new collection with new page identities. Only admins and managers of the target collection MUST be able to restore in place.
- **FR-020**: Before restoring an archive with a manifest, the system MUST validate its signature and every listed file hash. On any mismatch it MUST stop the restore without writing restored content and explain that the archive was changed after creation.
- **FR-021**: In-place restoration MUST match pages by their original page identity and restore their archived content and position in the target collection. It MUST update existing pages as a new recoverable version, restore deleted pages with their original identity and URL, create missing pages with their original identity and URL, and leave pages created after the archive untouched. Existing links, mentions, stars, and bookmarks MUST continue to refer to restored pages.
- **FR-022**: Restored attachments MUST reuse matching existing attachments where available and restore missing attachments from the archive, keeping them linked to the restored pages.
- **FR-023**: Restore MUST run as a background operation, expose progress for pages and attachments, and finish with a summary and a link to the collection.
- **FR-024**: Members, viewers, and guests MUST be able to see the last successful backup time on the overview of a collection included in a schedule. This status MUST NOT grant them access to destination settings, archives, or restore actions.
- **FR-025**: Self-hosted operators MUST be able to disable the feature at the instance level. The feature MUST support a workspace-level rollout on cloud and availability on self-hosted installations.
- **FR-026**: A backup run exceeding the configured maximum archive size (20 GB by default) MUST fail with a clear, recorded reason.
- **FR-027**: Destination and schedule creation, updates, and deletions, schedule runs, and restores MUST be recorded with the responsible user and network address; changed fields MUST be recorded when applicable. Secret values MUST NOT be included in change records.

### Key Entities *(include if feature involves data)*

- **Destination**: A workspace-owned connection to customer-controlled object storage, including its access details and last connection-check result.
- **Schedule**: A workspace-owned definition of backup scope, frequency, destination, retention, attachment choice, and pause state.
- **Backup run**: A record of a scheduled backup or restore, its initiating user when applicable, archive details, verification state, progress, outcome, and timestamps.
- **Change record**: An audit entry for a destination or schedule change, identifying the actor, network address, and changed fields without recording secret values.
- **Archive**: A full export of a schedule’s selected scope at a point in time, with page and attachment content and integrity information where created by Scheduled Backups.
- **Collection scope**: The set of collections covered by a schedule or selected as a restore target, subject to the user’s permissions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 95% of scheduled backup runs complete successfully.
- **SC-002**: The median scheduled backup duration is under 3 minutes for workspaces with less than 5 GB of content.
- **SC-003**: At least 20% of Business and Enterprise workspaces have one or more active schedules within 60 days after general availability.
- **SC-004**: Support tickets in the two quarters after general availability that report broken links after a restore fall to zero.
- **SC-005**: At least 30% of self-hosted instances reporting telemetry have a schedule within 90 days after general availability.
- **SC-006**: In-place restoration returns archived pages with their original IDs and URLs while leaving post-archive pages untouched in all acceptance tests.
- **SC-007**: Users can identify archive integrity failures before restored content is written, and invalid archives produce no content changes.

## Assumptions

- Whole-workspace backups exclude personal collections. Personal collection inclusion is outside this release.
- S3-compatible object storage is the only supported destination type in this release. SFTP, Google Drive, and Dropbox are excluded.
- Retention is a simple count of 1 to 365 archives; tiered daily/weekly retention is excluded.
- Members, viewers, and guests can see a collection’s last successful backup time, as stated in the primary user flows; this status does not grant further backup access.
- Cloud rollout is controlled by workspace eligibility and plan: feature-flagged during beta, then available to Business and Enterprise at general availability. Hourly schedules are Enterprise-only on cloud.
- Self-hosted installations have backups enabled by default and can disable them through instance configuration.
- The existing JSON export and import behaviors define compatibility for restoring as a new collection and for uploaded legacy exports.
- Customers are responsible for configuring encryption and access controls in their own storage service; Outline does not add client-side archive encryption in this release.
- Restoring in place may move an existing page with a matching globally unique identity into the selected target collection as part of restoring that collection’s archived structure.
