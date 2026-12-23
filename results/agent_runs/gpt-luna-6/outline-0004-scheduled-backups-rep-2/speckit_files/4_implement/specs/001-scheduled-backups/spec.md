# Feature Specification: Scheduled Backups

**Feature Branch**: `001-scheduled-backups`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Create scheduled, customer-owned backups for Outline workspaces and collections, with reliable restoration that preserves page identity and links."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Schedule a backup to customer storage (Priority: P1)

A workspace admin or authorized collection manager connects a customer-controlled storage destination and schedules recurring backups for collections they are allowed to manage. They can see whether the destination works, choose how often backups run, and confirm that completed archives are available in the destination.

**Why this priority**: Automatic off-site copies are the central value of the feature and enable recovery without relying on a person to export content manually.

**Independent Test**: Connect a destination, create a schedule for one or more permitted collections, advance to a scheduled run, and verify that a readable archive of the selected content appears in the destination with a successful run record.

**Acceptance Scenarios**:

1. **Given** an authorized user has access to a workspace, **When** they add a supported destination and check its connection, **Then** they see the outcome of each connection check step and can save the destination after a successful check.
2. **Given** a collection manager manages two collections, **When** they create a schedule for those collections, **Then** the schedule includes their current contents and future additions to those collections.
3. **Given** an administrator creates a schedule with no collections selected, **When** the schedule runs, **Then** it includes all workspace collections, including private collections, and excludes personal collections.
4. **Given** a schedule has completed, **When** an authorized user opens its history, **Then** they can see its outcome, timing, archive location and size.

---

### User Story 2 - Restore content without breaking references (Priority: P1)

A user with permission to restore selects a backup archive and restores it into a new collection or an existing collection. In-place restoration brings back archived pages under their original identities, so existing links and references continue to work, while pages created after the archive remain intact.

**Why this priority**: Recovery is only useful if it repairs the loss without creating a second set of pages or breaking links, mentions, stars and bookmarks.

**Independent Test**: Back up a collection, change or delete pages, then restore the archive in place. Verify archived pages retain their original IDs and URLs, changed pages have recoverable prior versions, and pages added after the archive remain unchanged.

**Acceptance Scenarios**:

1. **Given** an archive contains a page that still exists, **When** a user restores it in place, **Then** its archived title, content and position are restored under the same page identity and a prior version remains available in its history.
2. **Given** an archive contains a page that was deleted or is no longer present, **When** a user restores it in place, **Then** the page is returned with its archived identity and URL.
3. **Given** the target collection contains pages created after the archive, **When** an older archive is restored in place, **Then** those newer pages are left untouched.
4. **Given** a valid archive is selected, **When** a user chooses restore as a new collection, **Then** a new collection is created through the existing import experience.
5. **Given** an archive has a signed manifest, **When** its signature or a listed file's integrity check fails, **Then** restoration stops before changing workspace content and reports that the archive was changed after creation.
6. **Given** a user restores an archive, **When** restoration is running, **Then** they can see progress and, on completion, a summary and a link to the restored collection.

---

### User Story 3 - Maintain shared schedules and recoveries (Priority: P2)

Admins and collection managers who manage at least one collection in a schedule can maintain the shared schedule, review run outcomes, pause or resume it, and start an immediate run. Collection members, viewers and guests can see the latest backup time for a covered collection without receiving access to backup controls.

**Why this priority**: Schedules must continue to serve teams when their original creator is unavailable, while backup configuration remains limited to the right people.

**Independent Test**: Create a schedule, change its manager or creator's membership, and confirm eligible managers can maintain it while other members can only view the collection's backup status.

**Acceptance Scenarios**:

1. **Given** a schedule covers collections managed by multiple people, **When** a manager of any included collection edits or pauses it, **Then** the shared schedule reflects that change for all authorized users.
2. **Given** a scheduled backup is already running, **When** a user starts another run for the same schedule, **Then** no overlapping run starts and the user receives a notice.
3. **Given** a schedule is paused, **When** a scheduled time arrives, **Then** no archive is produced and the skipped outcome is recorded.
4. **Given** a collection is covered by an active schedule, **When** a member, viewer or guest opens its overview, **Then** they can see when it was last backed up but cannot change backup settings.

### Edge Cases

- A connection check fails at any step: show which step failed and the storage provider's returned status and response details so the user can diagnose access or configuration problems.
- A destination has no supplied access key and secret: use the server's configured default storage credentials. If only one of the two key fields is supplied, reject the incomplete credential pair with a clear error.
- A destination edit leaves its secret field empty: retain the saved secret; do not erase it or show the saved value in the interface.
- A destination is still used by one or more schedules: prevent its deletion and identify the dependency.
- A schedule reaches its retention limit: after a successful run, remove only the oldest archives in that schedule's own folder until the configured count is met.
- A schedule run fails repeatedly: after three consecutive failures, notify the schedule creator and workspace admins; do not disclose secret values in notifications or run records.
- A schedule is created or edited by a manager: allow only collections that person can manage to be selected or retained. Whole-workspace schedules are limited to administrators.
- A scheduled run is due while paused: record it as skipped. Resuming the schedule allows later due runs to proceed.
- An archive has no signed manifest: allow restoration of supported JSON export archives and identify them as created outside Scheduled Backups.
- An archive's original collection no longer exists: require the user to choose an eligible target for in-place restore; preserve the archived page identities.
- A page or attachment ID from an archive already exists: restore the page according to its identity and reuse an existing attachment where possible instead of duplicating it.
- A run exceeds the configured maximum archive size or a storage operation fails: mark the run failed, retain a user-readable reason and do not count it as a successful archive for retention purposes.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Workspace administrators MUST be able to enable or disable scheduled backups for their workspace. The feature MUST follow the workspace's availability and subscription rules.
- **FR-002**: Workspace administrators MUST be able to allow or disallow collection managers from setting up backups. This permission MUST be enabled by default.
- **FR-003**: Authorized users MUST be able to create and manage workspace-owned storage destinations with a name, provider, endpoint, region, bucket, optional prefix, path style, and optional access key credentials.
- **FR-004**: Destinations MUST support the named S3-compatible providers and a user-supplied compatible endpoint, including private-network storage. The endpoint MUST remain editable, and plain HTTP endpoints MUST be allowed for private deployments.
- **FR-005**: When explicit credentials are omitted, destination access MUST use the server's default storage credentials. When both saved credentials are set, authorized users MUST be able to edit other destination settings without re-entering the secret. Users with backup setup access and authorized management integrations MUST be able to read back the complete stored destination configuration, including credentials, for drift detection. The web interface MUST mask saved credentials, and secret values MUST not be recorded in activity events.
- **FR-006**: Users MUST be able to test a destination by writing, listing, reading and deleting a temporary object. The result MUST show the outcome of each step and, on failure, the returned storage status and response details.
- **FR-007**: Destinations MUST belong to the workspace. Eligible backup managers MUST be able to choose workspace destinations regardless of who created them. Only administrators or the destination creator may edit or delete a destination, and a destination in use by a schedule MUST NOT be deletable.
- **FR-008**: Authorized users MUST be able to create schedules with a name, one or more collections or whole-workspace scope, destination, optional schedule prefix, hourly/daily/weekly frequency, workspace-local run time, retention count from 1 to 365, and an attachment inclusion setting that defaults to on.
- **FR-009**: A whole-workspace schedule MUST include private collections and exclude personal collections. Only administrators may create a whole-workspace schedule.
- **FR-010**: Schedules MUST belong to the workspace and continue running if their creator leaves, is suspended or loses collection access. Every run MUST include the full current contents of its selected scope.
- **FR-011**: Administrators and managers of any collection included in a schedule MUST be able to edit, pause, resume, run immediately or delete that schedule. A manager MUST only be able to add collections they manage. Only administrators may manage a whole-workspace schedule.
- **FR-012**: A schedule MUST have no more than one run in progress at a time. An immediate run request during an active run MUST be ignored with a user-visible notice.
- **FR-013**: After a successful run, archives older than the schedule's retention count MUST be removed oldest first, and cleanup MUST be limited to that schedule's own archive folder.
- **FR-014**: Users with schedule access MUST be able to review run history, including start time, duration, archive path, size and outcome. Run history MUST be retained for 90 days and include failures and skipped runs.
- **FR-015**: After three consecutive failed runs, the schedule creator and workspace administrators MUST receive an email and an in-app notification.
- **FR-016**: Each scheduled archive MUST contain the existing JSON export content for its scope, including page identity, collection structure and included attachment files. Each archive MUST have a manifest listing the workspace, schedule, run time and file paths with their SHA-256 hashes, with a signature that can be verified for the workspace.
- **FR-017**: Scheduled archives MUST be stored under the destination prefix, followed by the schedule prefix or schedule name slug, followed by a UTC timestamp. Each run MUST produce a full archive; incremental archives are out of scope.
- **FR-018**: Authorized users MUST be able to browse archives at a destination, newest first, with schedule name, size and time, and upload a supported JSON export archive for restoration.
- **FR-019**: A user with restore permission MUST be able to restore an archive as a new collection or in place into a chosen collection. The target MUST default to the archived collection when it still exists.
- **FR-020**: In-place restoration MUST match pages by their archived identity. Existing pages MUST regain archived title, content and position as a recoverable new version; deleted or missing pages MUST return with their archived identity and URL; pages created after the archive MUST remain unchanged.
- **FR-021**: In-place restoration MUST reuse attachments whose identities still exist and restore other included attachments. Restored content MUST continue to reference the appropriate attachments.
- **FR-022**: Before making workspace changes, restoration MUST verify a scheduled archive's signature and every listed file hash. A mismatch MUST stop the restore and report that the archive was changed after creation. Supported archives without a manifest MUST remain restorable and be identified as created outside Scheduled Backups.
- **FR-023**: Restore operations MUST run with visible progress and provide a completion summary and a link to the resulting collection.
- **FR-024**: Administrators and members allowed to create collections MUST be able to restore as a new collection. Administrators and managers of the target collection MUST be able to restore in place. Viewers and guests MUST NOT be able to change backup settings or initiate restores.
- **FR-025**: Members, viewers and guests MUST be able to see the latest backup time on the overview of a collection covered by a schedule, without being given access to destination credentials, run controls or restore controls.
- **FR-026**: The system MUST enforce a configurable maximum size for a single archive, defaulting to 20 GB, and report a clear failed-run reason when the limit is exceeded.

### Key Entities *(include if feature involves data)*

- **Backup destination**: A workspace-owned connection to customer-controlled object storage, with connection details, provider settings and protected optional credentials.
- **Backup schedule**: A workspace-owned recurring instruction defining the collection scope, destination, timing, retention and attachment inclusion.
- **Backup run**: A recorded scheduled backup, immediate backup or restore operation, including its outcome, timing, archive reference and verification status where relevant.
- **Backup archive**: A full export of a workspace or selected collections, with content and optional attachments; scheduled archives also carry integrity information.
- **Collection and page**: The existing Outline content units included in backups. Page identity is preserved during in-place restoration so references remain valid.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 95% of scheduled backup runs complete successfully after general availability.
- **SC-002**: For workspaces with less than 5 GB of content, the median scheduled backup completes in under 3 minutes.
- **SC-003**: Within 60 days after general availability, at least 20% of Business and Enterprise workspaces have one or more active backup schedules.
- **SC-004**: During the two quarters after general availability, support tickets about restores breaking links decrease to zero.
- **SC-005**: Within 90 days after general availability, at least 30% of self-hosted instances reporting telemetry have an active schedule.
- **SC-006**: In-place restoration of an archive restores archived page identities and URLs without changing pages created after that archive.
- **SC-007**: Every archive modified after signing is rejected before any restored workspace content is written.

## Assumptions

- Whole-workspace backups exclude personal collections. The PRD explicitly defines this scope and lists including personal collections as an open question, so personal collections remain excluded for this release.
- Retention is a simple count of 1 to 365 archives. Tiered daily/weekly retention is deferred.
- Collection backup status is visible to members, viewers and guests, as stated in the persona and user-flow sections of the PRD.
- Cloud plan eligibility and rollout are controlled by workspace availability; hourly schedules are limited to Enterprise on cloud. Self-hosted operators may disable the feature.
- Customer-controlled S3-compatible storage is the only destination type in this release. SFTP, Google Drive and Dropbox are out of scope.
- Customer bucket encryption settings are used; Outline does not add client-side archive encryption in this release.
- Authorized management integrations can read back complete destination configuration, including stored credentials, to support configuration drift detection. The web interface masks saved credentials, and activity events omit them.
- Existing JSON export archives without a signed manifest remain valid restore inputs, but only signed scheduled archives can be cryptographically verified.
- The maximum archive size defaults to 20 GB and may be changed by the service operator.
- The workspace time zone controls scheduled run times. Timestamps in archive names and run records use UTC.
- A collection manager's authority to manage a shared schedule is based on managing at least one collection in that schedule; a whole-workspace schedule is administrator-managed.
