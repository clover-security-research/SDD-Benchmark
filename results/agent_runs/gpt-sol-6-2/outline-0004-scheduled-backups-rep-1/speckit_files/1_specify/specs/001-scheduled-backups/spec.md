# Feature Specification: Scheduled Backups

**Feature Branch**: Detached checkout

**Created**: 2026-12-09

**Status**: Draft

**Input**: Scheduled Backups PRD, draft v0.5, dated 7 December 2026.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Schedule an off-site backup (Priority: P1)

A workspace admin connects a company-owned bucket and schedules a daily backup of department collections. The admin can confirm that a copy was written and use run history as audit evidence.

**Why this priority**: Regular off-site copies remove the manual export and transfer steps.

**Independent Test**: Connect a supported bucket, configure a daily backup, let it run and confirm the archive and run history.

**Acceptance Scenarios**

1. **Given** a permitted bucket, **when** the admin checks connectivity, **then** write, list, read and delete each show their result.
2. **Given** a daily 02:00 schedule with retention of 30, **when** the 31st successful archive is written, **then** the oldest archive owned by that schedule is removed and the latest run shows its size, duration and location.
3. **Given** a whole-workspace schedule, **when** it runs after its creator leaves, **then** it includes current public and private workspace collections and excludes personal collections.

### User Story 2 - Recover pages after a bulk deletion (Priority: P1)

A collection manager picks an authorized archive and restores Runbooks in place. Existing incident tickets still link to the recovered pages.

**Why this priority**: Stable page identity preserves links and references after recovery.

**Independent Test**: Upload a valid archive of a collection, delete and edit archived pages, add a new page and restore the archive in place.

**Acceptance Scenarios**

1. **Given** removed pages and edits since backup, **when** an authorized in-place restore completes, **then** the removed pages are reachable at their original URLs, edited pages have recoverable prior versions and new pages remain intact.
2. **Given** a modified signed archive, **when** the restore is attempted, **then** the user sees the integrity error and workspace content remains unchanged.
3. **Given** a compatible manual JSON export, **when** an authorized member uploads it and chooses restore as new, **then** the origin notice appears and the completed restore links to a new collection with new page identities.

### User Story 3 - Share backup administration (Priority: P2)

Two practice heads share responsibility for one schedule while retaining control over where each collection's data can go.

**Why this priority**: Collection teams can keep backups running when a colleague is away.

**Independent Test**: Give two managers overlapping collection access, then exercise shared maintenance and attempt scope and destination changes.

**Acceptance Scenarios**

1. **Given** a schedule covering Litigation and Litigation Templates, **when** the manager of Litigation Templates changes the day and adds Litigation Precedents, **then** the change succeeds if they manage Precedents and the existing collections retain their approved destination and retention.
2. **Given** a manager who lacks Manage permission on another collection in the schedule, **when** they attempt to redirect that collection's content or browse an archive containing it, **then** the request is denied.
3. **Given** a viewer or guest who can read a backed-up collection, **when** they open its Overview, **then** they see the last successful backup time. Backup settings and archive browsing remain restricted.

### Edge Cases

- One missing credential field fails validation on creation. In edits, blank credential fields preserve saved values, and switching authentication mode requires an explicit choice.
- Concurrent due and manual runs produce at most one active backup per schedule. A duplicate manual request receives an informational toast.
- Destination deletion fails while referenced. Overlapping prefixes cannot cause one schedule to prune another schedule's objects.
- A deleted collection in an explicit scope never turns the schedule into a whole-workspace schedule.
- A page or attachment identity belonging to another workspace, or an inaccessible source collection, blocks an in-place restore before content changes.
- Missing signature, invalid signature, altered or unlisted files, unsafe paths and archives beyond extraction limits fail validation before content is written.
- Retention cleanup failures leave the uploaded archive available and surface a cleanup warning for retry.

## Requirements *(mandatory)*

### Functional Requirements

#### Destinations and access

- **FR-001**: Authorized users MUST be able to connect customer-owned Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage in interoperability mode, MinIO and other compatible storage. A destination has a name, provider, editable endpoint, region, bucket, optional prefix, path-style setting and authentication mode. Provider presets fill only endpoint and path style.
- **FR-002**: Explicit access key pairs MUST be supported, with encrypted storage and masked display. Self-hosted operators MUST be able to authorize server-provided credentials for approved destinations. Cloud connections MUST use customer-scoped credentials. Configuration reads for authorized automation MUST expose nonsecret settings and credential-change metadata sufficient for drift detection.
- **FR-003**: Connections MUST be confined to approved storage endpoints, including on redirects and address changes. Self-hosted operators may explicitly allow private HTTP storage. Cloud workspaces may use private storage reachable through an approved private connection. Runtime backup data MUST go only to customer-connected storage, apart from transient processing and user-initiated restore uploads.
- **FR-004**: Eligible users MUST be able to test saved or unsaved settings with write, list, read-back and delete checks under the configured prefix, each with a 20-second limit. Checks MUST isolate temporary objects and show per-step results, available HTTP status and bounded, redacted diagnostics rendered as text.
- **FR-005**: Destinations MUST be workspace-owned and visible and usable by admins and eligible collection managers. Only admins and eligible creators may edit or delete them. Deletion MUST be blocked while any schedule references the destination. Changes that redirect an existing schedule's data require authority over its entire scope.

#### Scheduling and monitoring

- **FR-006**: A schedule MUST specify a name, destination, optional extra prefix, collection scope, hourly/daily/weekly cadence in the workspace time zone, retention from 1 to 365 and an attachment switch enabled by default. Daily schedules accept a local time and weekly schedules also accept a weekday.
- **FR-007**: Admins MUST be able to schedule selected workspace collections or all non-personal collections, including private collections. Eligible managers MUST be able to create schedules for collections they manage. Each run captures the full current scope, including new pages and subpages. Workspace-owned schedules continue independently of the creator's membership or permissions.
- **FR-008**: Admins MUST be able to view and manage all schedules. Managers of any member collection may view, rename, reschedule, pause, resume, run or delete a shared schedule. Adding a collection requires Manage permission on it. Removing collections or changing retention, attachment inclusion or storage location requires authority over all affected collections. Whole-workspace schedules are administered only by admins.
- **FR-009**: Run now MUST request an immediate background run. Scheduled and manual triggers MUST share a single active-run limit per schedule. Successful ZIP archives MUST use the destination prefix, a schedule-specific folder based on its extra prefix or slug and a UTC timestamp filename. After successful upload, retention MUST prune only archives owned by that schedule, oldest first.
- **FR-010**: Per-schedule history MUST retain start time, duration, archive path, size and complete, failed or skipped outcome for 90 days. Failed runs show safe provider diagnostics. Due occurrences while paused are recorded as skipped. At the third consecutive failure, active workspace admins and the creator if still an eligible member receive email and in-app notifications.
- **FR-011**: A successful backup MUST update the last-backed-up indicator for every included collection. Anyone with read access to a collection may see this timestamp in Overview.

#### Archive and restore

- **FR-012**: Archives MUST be compatible with JSON export version 2, preserving collection structure, page IDs and URL IDs, attachment IDs and included attachment files. Each scheduled archive includes a workspace-bound signed manifest identifying the workspace, schedule, run time and SHA-256 digest of every payload file.
- **FR-013**: Authorized users MUST be able to browse permitted archives by destination, newest first, with schedule name, size and time, or upload a compatible ZIP. Listing and retrieval MUST enforce the workspace and the user's access to the full archived scope. Knowing a destination or object key confers no restore authority.
- **FR-014**: Admins and members allowed to create collections MUST be able to restore as new with fresh collection and page identities, subject to source authorization. Admins and eligible managers MUST be able to restore in place into an existing authorized target. The dialog defaults to the original collection when available and authorized. In-place restores apply one source collection per target operation.
- **FR-015**: Before writing content, Outline MUST verify a signed archive's workspace, signature and complete payload hashes. Integrity failures show “This archive was changed after it was created”. Compatible unsigned exports may be uploaded and are labeled “Created outside Scheduled Backups”. Scheduled archives require signature verification, and incomplete signature metadata fails validation.
- **FR-016**: In-place restore MUST match pages by ID, restore archived titles, content and hierarchy and preserve original IDs and URLs for active, trashed and missing pages. Updates to existing pages MUST create undoable revisions. Pages moved since backup may be moved to the authorized target only when the requester has authority over the current source. Pages absent from the archive remain in place with their content intact. Existing links, mentions, stars, bookmarks and pins referencing restored identities continue to resolve where those references and permissions survive.
- **FR-017**: Restore MUST reuse an existing attachment only when it belongs to the workspace and is authorized for the restored content. Otherwise it MUST restore included attachment bytes and update references as needed. Missing bytes for unavailable attachments MUST be reported in the summary. Restore runs in the background with page and attachment progress and a completion summary with a collection link. Restored content becomes visible in collaboration and search.
- **FR-018**: The installation MUST enforce a configurable per-archive size limit of 20 GB by default, with a clear failure reason. Restore MUST validate archive structure, paths and extraction limits before content changes. Restore authorization MUST remain valid when the job begins applying changes.

#### Rollout and audit

- **FR-019**: Cloud availability MUST be workspace-gated during the planned 1 February 2027 beta and limited to Business and Enterprise at planned GA on 20 April 2027. Cloud hourly scheduling requires Enterprise. Self-hosted availability defaults on and is operator-disableable. Workspace admins control feature availability and a default-on collection-manager delegation setting.
- **FR-020**: Destination creation, edits and deletion, schedule creation, edits, deletion and manual runs, and restores MUST be auditable with actor, originating IP and changed field names, with secrets excluded. Operational measurements MUST include run outcomes, run duration, archive size, restore duration and check failures by provider.

### Key Entities

- **Backup destination** — Workspace-owned storage configuration, creator, authentication mode and connection-check status.
- **Backup schedule** — Workspace-owned scope, destination, cadence, retention, attachment setting, creator and paused state.
- **Backup or restore run** — Execution record with initiating actor when applicable, timestamps, progress, outcome and archive information.
- **Archive** — A full export of the run's scope, with verification metadata for scheduled copies.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 20% of eligible Business and Enterprise workspaces have an active schedule within 60 days of GA.
- **SC-002**: At least 95% of attempted scheduled runs complete successfully, with a median duration under three minutes for workspaces under 5 GB. Paused occurrences are excluded.
- **SC-003**: Zero support tickets tagged restore report links broken by a restore in the two quarters following GA.
- **SC-004**: At least 30% of telemetry-reporting self-hosted instances have a schedule within 90 days of GA.
- **SC-005**: In acceptance testing, all original URLs for a batch of 300 restored pages resolve for authorized readers, and pages created after the backup remain intact.
- **SC-006**: Every tested archive integrity failure prevents changes to workspace content.

## Assumptions

- Personal collections are excluded from whole-workspace backups. SFTP and other non-S3 destinations, tiered retention, incremental backups, product-side archive encryption and paragraph or revision restore are outside this release. Bucket encryption is customer-managed.
- Viewers and guests with collection read access see its backup timestamp. Restore as new from a user-provided compatible export remains available to members who can create collections. Delegated access to backup settings, destinations and in-place restore follows the manager toggle.
- The PRD's shared schedule workflow is preserved for routine operations. Scope and storage changes require the permissions in FR-005 and FR-008. Existing archived scope governs discovery even after schedule edits or deletion. Unattributed objects can be supplied through upload, subject to restore validation.
- Endpoint restrictions, redacted diagnostics and nonsecret automation reads replace the PRD's unrestricted connection behavior, raw error passthrough and credential readback. Cloud access to private endpoints depends on approved connectivity. Server credentials are an operator-authorized self-hosted option.
- Daily and weekly occurrences in a daylight-saving gap run at the next valid local time. Repeated local occurrences run once. Disabling the feature stops new backup operations, and missed occurrences are not replayed.
- The default 20 GB cap applies to the ZIP. Operators must raise it for 40 GB archives. Attachment omission preserves metadata where possible and may limit recovery when the original bytes are gone.
- Restores use the existing JSON export interchange format. Stable page identities preserve surviving references. Recreating separately deleted personal reference records is outside scope. An in-place restore requires an existing target. Signed archives are verified within their originating workspace.
