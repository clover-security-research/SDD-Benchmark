# Feature Specification: Scheduled Backups

**Feature Branch**: `001-scheduled-backups`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: PRD: Scheduled Backups (Draft v0.5, 7 December 2026)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect storage and schedule backups (Priority: P1)

Workspace admins and collection managers connect a storage destination they control, confirm that Outline can use it, and set a schedule for the collections they are allowed to manage. Backups continue to run even if the person who created the schedule leaves or loses access.

**Why this priority**: Automatic off-site copies are the core customer need and must be in place before recovery from those copies has value.

**Independent Test**: Connect a compatible bucket, create a schedule for one or more managed collections, and confirm a complete archive appears at the configured location after its scheduled time.

**Acceptance Scenarios**:

1. **Given** a user allowed to set up backups and a compatible destination, **When** they check the connection, **Then** they see the result of writing, listing, reading, and deleting a temporary file, including the storage service’s failure details when a step fails.
2. **Given** a collection manager who manages two collections, **When** they schedule those collections for daily backup, **Then** the schedule includes their current and future pages and runs at the configured local time.
3. **Given** an administrator creating a schedule without selecting collections, **When** the schedule runs, **Then** it backs up every workspace collection, including private collections, and excludes personal collections.
4. **Given** a scheduled run is in progress, **When** another user requests an immediate run of the same schedule, **Then** no overlapping run starts and the user is informed.
5. **Given** a schedule has completed successfully and exceeds its retention count, **When** retention is applied, **Then** the oldest archives for that schedule are removed without affecting other schedules’ archives.

---

### User Story 2 - Restore a collection without breaking references (Priority: P1)

An authorized user restores a selected archive either as a new collection or into an existing collection. In-place recovery brings back archived pages and their stable identities while leaving pages created after the archive untouched.

**Why this priority**: Recovery is the defining value of a backup. Keeping page identities and references intact addresses the reported harm from today’s import-based restores.

**Independent Test**: Delete pages from a collection, restore a pre-deletion archive in place, and confirm the pages and their links return while later-created pages remain.

**Acceptance Scenarios**:

1. **Given** a verified archive and a collection the user manages, **When** they restore it in place, **Then** archived pages are restored with their original identities and URLs, existing pages receive recoverable restored versions, and newer pages remain unchanged.
2. **Given** an archived page no longer exists, **When** it is restored in place, **Then** it returns with its archived identity and URL, and references to it resolve again.
3. **Given** attachments in the archive that still exist in Outline, **When** their pages are restored, **Then** those attachments are reused; missing attachments are restored from the archive.
4. **Given** a valid archive, **When** an authorized user chooses restore as a new collection, **Then** a new collection is created using the existing import behavior and new page identities.
5. **Given** a restore is underway, **When** the user checks its progress, **Then** they can see progress for pages and attachments and, when it finishes, a summary and link to the resulting collection.

---

### User Story 3 - Review backup health and history (Priority: P2)

People who manage backups review run history, identify failures, and see when a scheduled collection was last backed up. Repeated failures reach the schedule creator and workspace administrators.

**Why this priority**: Clear evidence and timely failure notices help customers trust backups and meet their audit needs.

**Independent Test**: Run a schedule successfully and with a simulated failure, then verify the history, last-backed-up display, and notification behavior.

**Acceptance Scenarios**:

1. **Given** a schedule with prior runs, **When** an authorized manager opens its history, **Then** they can review each run’s start time, duration, archive location, size, outcome, and failure details when applicable for 90 days.
2. **Given** three consecutive failed runs, **When** the third failure is recorded, **Then** the schedule creator and workspace administrators receive an email and an in-app notification.
3. **Given** a collection is part of a schedule, **When** a member, viewer, or guest opens its overview, **Then** they can see when it was last backed up and cannot access backup settings or other collections’ content through that display.

---

### User Story 4 - Browse and trust archives (Priority: P2)

An authorized user browses archives in a connected destination or uploads an archive, checks its origin and integrity, and chooses a permitted restore action.

**Why this priority**: Users need to find the right recovery point and know whether a scheduled archive has been altered.

**Independent Test**: Browse a destination and upload both a signed archive and an ordinary JSON export, then verify ordering, origin labels, and integrity handling.

**Acceptance Scenarios**:

1. **Given** archives in an authorized destination, **When** a user opens the archive browser, **Then** archives are ordered newest first and show their schedule, size, and time.
2. **Given** an archive with a manifest whose signature or file checksum does not match, **When** a user attempts restoration, **Then** restoration stops before making changes and reports that the archive was changed after creation.
3. **Given** a JSON export without a backup manifest, **When** a user browses or uploads it for restoration, **Then** it is identified as created outside Scheduled Backups and remains eligible for supported restore modes.

### Edge Cases

- A destination endpoint is unreachable, credentials are missing or invalid, or a provider returns an error: show which connection step failed and its returned status and response details; do not save a successful check result.
- A destination is still used by a schedule: prevent deletion and identify the schedules that depend on it.
- A backup exceeds the configured maximum archive size: fail the run with a clear reason and preserve earlier archives.
- A schedule is paused when due: record a skipped outcome; resuming it returns it to future scheduled operation.
- A user can manage only some collections in a shared schedule: show and permit operations only for collections they are allowed to access; archive content and restore choices must not reveal other collections’ content.
- A target collection from an archive no longer exists: require the user to choose an eligible existing target or restore as a new collection if authorized.
- An archive is incomplete, malformed, or exceeds supported archive limits: stop the restore without applying partial changes and report that the archive cannot be restored.
- A destination contains archives from multiple schedules: retention and deletion affect only the schedule that owns the archive.
- A schedule creator leaves, is suspended, or loses collection access: the schedule continues, while subsequent management remains limited to authorized administrators and collection managers.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Workspace administrators MUST be able to enable or disable backups for their workspace and control whether collection managers may set up backups. Collection-manager setup MUST be enabled by default.
- **FR-002**: Cloud workspaces MUST be able to enable the feature during the beta by workspace flag, with general availability for Business and Enterprise plans. Self-hosted instances MUST have the feature enabled by default and operators MUST be able to disable it. Hourly schedules MUST be limited to Enterprise cloud workspaces.
- **FR-003**: Authorized users MUST be able to create workspace-owned destinations for S3-compatible object storage, including Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage interoperability mode, MinIO, and other compatible services.
- **FR-004**: A destination MUST support a name, provider, editable endpoint, region, bucket, optional prefix, path-style setting, and optional access key credentials. When credentials are omitted, the service MUST use its configured default cloud credentials.
- **FR-005**: A connection check MUST perform temporary write, list, read, and delete operations under the destination prefix, report each result, and show the provider’s returned status and response body unmodified on failure. Each step MUST have a 20-second time limit.
- **FR-006**: When an existing destination is edited, leaving a saved secret field empty MUST preserve its stored value. User interfaces MUST mask stored key material, and secrets MUST NOT appear in activity events or logs.
- **FR-007**: Only workspace administrators and the person who added a destination may edit or delete it, and a destination MUST NOT be deleted while any schedule uses it.
- **FR-008**: Authorized users MUST be able to create schedules with a name, one or more collections or whole-workspace scope, destination, optional schedule prefix, hourly/daily/weekly frequency, local run time, retention count from 1 through 365, and an include-attachments option enabled by default.
- **FR-009**: Only workspace administrators MUST be able to schedule whole-workspace backups. These backups MUST include all workspace collections, including private collections, and MUST exclude personal collections.
- **FR-010**: Scheduled backups MUST capture the selected scope as it exists at run time, including pages and sub-pages added after schedule creation, and MUST continue independently of the creator’s account status or permissions.
- **FR-011**: Administrators and managers of collections in a schedule MUST be able to manage that schedule. Collection managers MUST only add collections they can access, and schedule management or archive restoration MUST NOT grant access to content in collections they otherwise cannot access.
- **FR-012**: A schedule MUST allow pause, resume, run now, edit, and delete actions for authorized managers. A second request to run a schedule while its run is active MUST be ignored and clearly reported.
- **FR-013**: Each scheduled run MUST create a full archive of its selected scope. After a successful run, archives beyond the schedule’s retention count MUST be removed oldest first from that schedule’s own location only.
- **FR-014**: The system MUST keep run history for 90 days, including start time, duration, archive location, size, outcome, and provider failure details where relevant. Paused due runs MUST be recorded as skipped.
- **FR-015**: After three consecutive failed runs, the schedule creator and workspace administrators MUST receive both email and in-app notifications.
- **FR-016**: Scheduled archives MUST be available in the existing JSON export format and include a signed manifest identifying the workspace, schedule, run time, and a checksum for every archived file.
- **FR-017**: Archive locations MUST use the destination prefix, followed by the schedule-specific prefix or name, and a UTC timestamp. Browsing MUST show available archives newest first with schedule name, size, and time.
- **FR-018**: Before restoring a scheduled archive, the system MUST verify its signature and all listed file checksums. If verification fails, it MUST stop before writing restored content and report that the archive was changed after creation.
- **FR-019**: Users MUST be able to upload archives for restoration, including JSON exports created outside Scheduled Backups. Archives without a backup manifest MUST be identified as created outside Scheduled Backups.
- **FR-020**: Restore MUST support creating a new collection with new page identities and restoring into an existing collection. Restore-in-place MUST default to the archived collection when it still exists and the user is authorized to restore there.
- **FR-021**: Restore-in-place MUST match pages by their archived identity, restore their archived title, content, and position as a recoverable version, and retain original page identities and URLs when bringing back deleted or missing pages. Pages created after the archive MUST remain untouched.
- **FR-022**: Restored page references, mentions, stars, and bookmarks MUST continue to resolve when their referenced pages are restored. Existing attachments MUST be reused; attachments absent from the workspace MUST be restored from the archive.
- **FR-023**: Restore MUST run with visible progress for pages and attachments and finish with a summary and a link to the resulting collection.
- **FR-024**: Members, viewers, and guests MUST be able to see the last-backup time on a scheduled collection’s overview, without seeing backup settings or gaining access to backup content.
- **FR-025**: The system MUST enforce a configurable maximum archive size, defaulting to 20 GB, and explain clearly when a backup exceeds the limit.
- **FR-026**: The system MUST record backup destination, schedule, run, and restore activity with actor, IP, and changed fields where applicable, excluding secrets.
- **FR-027**: Personal collection backups, differential backups, non-S3 destinations, and revision- or paragraph-only restores MUST remain outside this release.

### Key Entities *(include if feature involves data)*

- **Destination**: A workspace-owned connection to a customer-controlled object storage bucket, with access settings, a display name, and recent connection-check result.
- **Schedule**: A workspace-owned definition of backup scope, destination, timing, archive retention, attachment inclusion, and pause state.
- **Backup run**: A record of a scheduled backup or restore, including its actor when user-started, status, time, archive details, verification result, and failure information.
- **Archive**: A full snapshot of the selected export scope, its attachments, and a signed manifest used to detect later changes.
- **Restore operation**: A user-requested recovery of an archive into a new collection or an authorized existing collection, with progress and completion details.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 95% of scheduled backup runs complete successfully after launch.
- **SC-002**: For workspaces under 5 GB, the median scheduled backup completes in under 3 minutes.
- **SC-003**: At least 20% of Business and Enterprise workspaces have an active schedule within 60 days of general availability.
- **SC-004**: Within two quarters after general availability, support tickets about broken links after restore fall to zero.
- **SC-005**: At least 30% of self-hosted instances reporting telemetry have an active schedule within 90 days.
- **SC-006**: In-place recovery preserves the original URLs of all restored archived pages, and pages created after the selected archive remain unchanged.
- **SC-007**: Users can identify a failed connection-check step and its storage-provider explanation without contacting support.
- **SC-008**: Every signed archive altered after creation is rejected before restored content is written; archives without a manifest remain clearly identifiable and restorable.

## Assumptions

- Whole-workspace schedules exclude personal collections. The PRD’s open question about including them is resolved conservatively to avoid backing up individually owned content without an explicit scope and consent model.
- S3-compatible object storage is the only destination type in this release; SFTP, Google Drive, and Dropbox remain out of scope.
- Retention is a single count of 1–365 archives per schedule; tiered daily/weekly retention is deferred.
- The “Last backed up” indicator is visible to members, viewers, and guests on collections included in schedules, as stated in the persona and flow requirements.
- Collection managers may collaborate on schedules containing collections they manage, but this capability does not grant them access to backup content from collections they cannot access. Restore choices and archive content are limited by the user’s existing collection permissions.
- Customers are responsible for configuring encryption offered by their storage provider; Outline does not encrypt archive contents client-side in this release.
- Existing JSON export and import archives remain supported, including archives without a signed manifest.
- The target release is Outline 1.16, with the beta and general-availability rollout and plan entitlements described in the PRD.
