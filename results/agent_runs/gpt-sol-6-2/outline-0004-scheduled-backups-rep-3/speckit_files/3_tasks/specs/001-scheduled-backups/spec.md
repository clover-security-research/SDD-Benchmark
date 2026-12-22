# Feature Specification: Scheduled Backups

**Feature Branch**: Existing detached checkout  
**Created**: 2026-12-09  
**Status**: Draft  
**Input**: Scheduled Backups PRD, draft v0.5, updated 7 December 2026.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep automatic off-site copies (Priority: P1)

A workspace admin connects customer-owned storage and schedules recurring backups with a defined retention count.

**Why this priority**: Automatic copies remove recurring manual export work and provide audit evidence.

**Independent Test**: Connect a test bucket, schedule a daily backup, and verify the stored archives and run history across two scheduled times.

**Acceptance Scenarios**

1. **Given** a reachable bucket and authorized credentials, **when** an admin checks it, **then** the UI reports separate results for write, list, read, and delete.
2. **Given** a daily schedule set to 02:00 in the workspace time zone with retention of one, **when** the second backup succeeds, **then** the destination holds the new full archive and the old archive is removed from that schedule's folder.
3. **Given** an active schedule whose creator has left, **when** it becomes due, **then** it includes eligible pages added since the previous run and updates the included collections' backup timestamps.
4. **Given** three consecutive failed runs, **when** the third failure is recorded, **then** workspace admins and the eligible creator receive email and in-app notifications.

### User Story 2 - Restore pages with working links (Priority: P1)

A collection manager recovers deleted pages and rolls edited pages back to the archived version while preserving page identity.

**Why this priority**: Recovery preserves links from inside and outside Outline and lets users undo revisions.

**Independent Test**: Restore a fixture archive containing edited, moved, trashed, and permanently removed pages into an authorized collection with a newer page.

**Acceptance Scenarios**

1. **Given** an authorized target and archive, **when** the restore finishes, **then** archived pages resolve through their original URLs, archived edits are available as a new revision, and the newer page remains intact.
2. **Given** a changed signed archive, **when** either restore mode is requested, **then** verification fails with “This archive was changed after it was created” and workspace content is untouched.
3. **Given** an uploaded legacy JSON export, **when** an authorized user restores it as a new collection, **then** the UI identifies its provenance and reports progress, a completion summary, and a link to the new collection.

### User Story 3 - Share backup administration across collection managers (Priority: P2)

Collection managers use shared destinations and maintain schedules for related collections.

**Why this priority**: Departments can operate their own backups without waiting for workspace admins.

**Independent Test**: Use two managers with overlapping permissions, an admin, and a viewer in one workspace.

**Acceptance Scenarios**

1. **Given** a schedule covering two collections and a manager of one of them, **when** that manager changes the timing and adds another collection they manage, **then** the schedule keeps its existing scope and includes the newly authorized collection.
2. **Given** the same schedule, **when** that manager tries to redirect it without authority over the other collection, **then** the change is rejected and the destination and prefix are preserved.
3. **Given** a viewer who can read a backed-up collection, **when** they open its Overview, **then** they see the last successful backup time while backup settings and archives remain inaccessible.

### Edge Cases

- A duplicate Run now request during a queued or active run produces a toast and creates no second run. Paused due occurrences appear as skipped.
- A failed or oversized backup leaves existing archives intact. Retention skips unrelated files, including those in similarly named folders.
- If a collection disappears, its schedule never expands to whole-workspace scope. A schedule with no remaining eligible collection fails visibly.
- A restore with page identifiers belonging to another workspace or to a collection the actor cannot manage fails before changing content. Attachment identifier matches require equivalent access and workspace checks.
- For daylight-saving changes, a nonexistent local time runs at the next valid instant and a repeated local time runs once at the first occurrence.
- Restores of archives created without attachments preserve available references and report unavailable attachments in the summary.

## Requirements *(mandatory)*

### Functional Requirements

#### Destinations

- **FR-001** — Destinations MUST have a name, provider, editable endpoint URL, region, bucket, optional path prefix, path-style switch, and a credential source. Provider presets MUST cover Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage interoperability mode, MinIO, and Other S3-compatible. Presets fill only the endpoint and path style.
- **FR-002** — Destinations MUST support customer-managed access key pairs and a customer-controlled runtime identity where configured. Both key fields are required when supplying new explicit credentials. Credentials MUST be protected at rest and withheld from read responses, logs, and diagnostics. Authorized automation MUST be able to read nonsecret configuration, credential mode, masked identifiers, and a credential change indicator for drift detection.
- **FR-003** — Administrators and eligible collection managers MUST be able to check saved or unsaved destinations. The check MUST report write, list, read, and delete separately, with a 20-second limit per step, using a disposable object under the selected prefix. Failures MUST show the provider status when available and bounded, redacted diagnostic text. Saved destinations retain the last check time and outcome.
- **FR-004** — Destinations MUST support private-network storage and HTTP on operator-authorized private connections. Hosted destinations require approved private connectivity for private endpoints. Destination requests MUST stay within authorized endpoints and credential scope. Backups MUST use customer-owned storage and credentials.
- **FR-005** — Enabled workspace admins and eligible collection managers MUST be able to list, inspect, create, and select shared workspace destinations. Only admins and eligible creators may edit or delete them. Blank secret inputs on edit retain saved credentials. Changing the associated endpoint, bucket, or effective base prefix requires administrator approval and authorization over the resulting backup scope. Deletion MUST be rejected while any schedule references the destination.

#### Schedules and archives

- **FR-006** — A schedule MUST have a name, destination, optional extra prefix, explicit collection scope or whole-workspace scope, frequency, retention count from 1 to 365, and an attachment switch enabled by default. Frequencies are hourly, daily at a selected time, and weekly at a selected weekday and time in the workspace time zone.
- **FR-007** — Whole-workspace schedules MUST be admin-only and include private collections while excluding personal collections. Managers may create schedules only for collections they manage. Schedules MUST continue independently of the creator and export the full eligible scope as it exists when the run starts.
- **FR-008** — Admins and eligible managers of at least one scheduled collection MUST be able to view, rename, reschedule, pause, resume, run, or delete that schedule. Adding collections requires Manage permission on each added collection. Changes that redirect output or alter retention, remove collections, or change attachment inclusion require Manage permission on every affected collection or admin authority. A manager cannot convert a schedule to whole-workspace scope. Collection pickers show authorized choices.
- **FR-009** — Run now MUST start a backup immediately through background processing. Each schedule MUST have at most one queued or active backup. A duplicate request MUST show an already-running toast. A paused schedule MUST skip automatic occurrences and MAY be run manually.
- **FR-010** — Successful runs MUST write a full version 2 Outline JSON export ZIP containing export metadata, collection structure and pages, and attachment metadata and files when enabled. The archive path MUST combine destination prefix, schedule prefix or slug, and a UTC timestamp. Effective folders MUST be exclusive to one schedule, including after configuration changes. After success, retain the newest configured number in the current folder and delete only that schedule's older archives, oldest first.
- **FR-011** — Archives MUST carry a workspace-signed manifest identifying the workspace, schedule, and run time and authenticating the path and integrity of each payload file. The format MUST include manifest.json and manifest.sig.
- **FR-012** — Schedules MUST display run start time, duration, archive path, size, and outcome for 90 days. Outcomes include Complete, Failed with a redacted provider diagnostic where applicable, and Skipped because paused. Three consecutive failures MUST trigger one email and in-app alert per eligible creator and workspace admin per failure streak, reset by a successful run.
- **FR-013** — Readable collections MUST show their latest successful backup time on Overview for members, viewers, and guests. Successful runs update that indicator for included collections. Viewers and guests MUST have no backup settings access.

#### Restore

- **FR-014** — The archive browser MUST list authorized archives under the selected destination prefix, newest first, with schedule name, size, and time. Access requires authority over all source collections covered by the archive. Whole-workspace archives are admin-only. Authorized initiators MAY also upload compatible JSON export ZIPs.
- **FR-015** — Admins and members who can create collections MUST be able to restore as new collections using ordinary JSON import semantics and new page identifiers. Admins and eligible collection managers MUST be able to restore in place into collections they manage. An existing source collection is preselected when authorized. Multi-collection archives require explicit source selection for in-place restores.
- **FR-016** — In-place restores MUST match pages by archived page ID, update title, content, and position, revive trashed or deleted pages, and recreate missing pages with original page IDs and URL IDs. Existing moved pages require authorization over both current and target collections. Existing edits MUST be recoverable through revision history. Restores MUST preserve unrelated pages and retain link, mention, star, and pin behavior wherever the corresponding reference still exists.
- **FR-017** — Restores MUST reuse authorized existing attachments by ID and recover other included attachments from the archive. Restored content MUST resolve to the correct attachment. Search and active collaborators MUST reflect restored content through normal updates.
- **FR-018** — Before either restore mode writes workspace content, it MUST validate archive limits, verify the manifest signature against the workspace signing identity, and check every payload file for integrity and complete manifest coverage. A bad signature, mismatched or extra payload, or incomplete manifest pair MUST cause the specified tampering error. Known scheduled archives with missing manifests MUST also fail. Compatible unsigned uploads MUST be labeled “Created outside Scheduled Backups” before confirmation.
- **FR-019** — Restore MUST run in the background, show page and attachment progress, and display a completion summary with a collection link or a clear failure outcome. Authorization MUST be checked again when queued restore work begins.

#### Availability and operational evidence

- **FR-020** — Workspace admins MUST control backup availability and manager setup access, with manager setup enabled by default. Disabling manager setup removes delegated backup administration and in-place restore access. Disabling the feature stops new operations. Cloud availability MUST be controlled per workspace during beta, then offered on Business and Enterprise at GA, with hourly frequency limited to Enterprise. Self-hosted availability MUST default on with an operator override and use existing background processing.
- **FR-021** — An operator-configurable single-archive limit MUST default to 20 GB. Oversized archives MUST fail with a clear size-limit message.
- **FR-022** — Authenticated automation MUST support destination list, inspect, create, update, delete and connection check, schedule list, inspect, create, update, delete, run, pause and resume, and archive list and restore under the same permissions as the UI.
- **FR-023** — Destination creation, updates and deletion, schedule creation, updates, deletion and manual runs, and restore requests MUST record actor, IP, and changed nonsecret fields where applicable. Operators MUST have metrics for outcomes, backup duration, size, restore duration, and connection failures by provider.

### Key Entities

- **Backup destination** — Workspace-owned storage configuration with a creator, credential mode, and connection-check results.
- **Backup schedule** — Workspace-owned recurrence and retention policy linking a destination to a backup scope.
- **Backup run** — Scheduled occurrence or manual execution with timing, outcome, archive details, and actor where applicable.
- **Backup archive and manifest** — Portable export and its source, contents, and integrity evidence.
- **Restore run** — Background recovery linking an archive, initiator, mode, target, verification result, progress, and outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within 60 days of GA, 20% of Business and Enterprise workspaces have an active schedule.
- **SC-002** — At least 95% of attempted scheduled runs succeed. Median completion is under three minutes for workspaces under 5 GB.
- **SC-003** — Support receives zero restore tickets reporting broken links in the two quarters after GA.
- **SC-004** — Within 90 days of GA, 30% of self-hosted instances reporting telemetry have a schedule.
- **SC-005** — In acceptance fixtures, 100% of original restored page URLs resolve, all newer pages remain intact, and all tampered archives fail before changing workspace content.

## Assumptions

- Personal collections remain outside whole-workspace backups, with owner opt-in deferred. The release supports S3-compatible storage only. Ordering future destination types is outside this release. Retention uses a single archive count. Viewers and guests with read access see the Overview indicator.
- Managers share routine maintenance under FR-008, with scope changes checked against Manage permission. The Flow C editor is assumed to manage the collection being added. Destination redirects and output-affecting changes use the stricter permissions in FR-005 and FR-008 to preserve collection access boundaries.
- The PRD's raw provider responses and credential readback are represented by safe diagnostics and nonsecret drift metadata. Runtime identity is available only when customer-controlled. Private storage requires a reachable and authorized network path.
- An archive with unknown source scope is visible to admins only in destination browsing. Uploaded legacy archives are treated as unverified content, with normal target authorization and identifier ownership checks. Old references can be preserved where their records still exist. User-created data newer than the archive is preserved when merging collection structure.
- Retention applies to the current folder after a successful run. Archives in a former folder remain available under normal access rules and can be managed by the storage owner. A failed cleanup is visible in run history and can be retried after the next successful backup.
- Paused occurrences do not count toward failure streaks. Disabled workspaces stop accepting new backup and restore work. Outstanding work and storage lifecycle policies remain subject to the customer's storage configuration.
- Release 1.16 targets cloud beta on 1 February 2027, feature freeze on 26 March, and GA on 20 April. Existing JSON exports, deployment reachability, bucket permissions, and existing notification and collection access behavior are dependencies. Operators handling archives above 20 GB must raise the cap.
- Incremental copies, client-side archive encryption, and paragraph or individual revision restore are outside scope. Bucket encryption is customer-managed.
