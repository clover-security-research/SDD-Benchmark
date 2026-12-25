# Feature Specification: Scheduled Backups

**Feature Branch**: `001-scheduled-backups`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Scheduled Backups PRD (v0.5): automatic off-site backups of collections or the whole workspace into customer-owned S3-compatible storage, with restore (as a new collection or in place, preserving page ids and URLs), integrity-checked archives, run history, and collection-manager self-service."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect and verify a backup destination (Priority: P1)

An admin (or, while allowed, a collection manager) connects a storage bucket the workspace owns: Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage (interoperability mode), MinIO, or any other S3-compatible service. Choosing a provider pre-fills the endpoint and path style, which stay editable. They run **Check connection**, which performs four steps (write a small test file under the prefix, list the prefix, read the file back, delete it) and shows a tick or failure for each. On failure, the HTTP status and the storage service's response body are shown so the real reason (for example a signature or bucket-policy error) is visible.

**Why this priority**: Nothing else works without a verified destination, and diagnosing connection problems was the answer in most export-to-S3 support tickets.

**Independent Test**: Add a destination for a test bucket, run Check connection and see four ticks; then enter a wrong secret and see the failing step with the storage service's status and message.

**Acceptance Scenarios**:

1. **Given** an admin on Settings → Backups → Destinations, **When** they choose Amazon S3, enter bucket, region and prefix, leave key fields empty (where permitted, see FR-006) and click Check connection, **Then** four steps run and show ticks, and saving makes the destination available to everyone allowed to set up backups.
2. **Given** a self-hosted workspace and a MinIO endpoint of the form `http://minio.corp.internal:9000`, **When** the admin saves and checks it, **Then** a plain-`http` endpoint is accepted and works.
3. **Given** wrong credentials, **When** Check connection runs, **Then** the failing step shows the HTTP status and the service's response body (shortened if very long, never containing secrets).
4. **Given** an existing destination with a saved secret, **When** a user edits only the prefix and leaves the secret field empty, **Then** the saved secret is kept.
5. **Given** a destination used by at least one schedule, **When** someone tries to delete it, **Then** deletion is refused and the schedules using it are named.

---

### User Story 2 - Schedule recurring backups (Priority: P1)

An admin or collection manager creates a schedule: name, collections (or none for the whole workspace, admins only), destination, optional extra folder, frequency (hourly, daily at a time, weekly on a day and time, in the workspace time zone), retention (1–365) and an Include attachments switch (default on). Runs happen automatically, archive to the destination, enforce retention, and appear in run history. Schedules can be paused, resumed, run now, edited and deleted.

**Why this priority**: This is the core value: automatic off-site copies with evidence for auditors.

**Independent Test**: Create a daily schedule for two collections, use Run now, and confirm an archive appears in the bucket under the schedule's folder and in run history with size, duration and outcome.

**Acceptance Scenarios**:

1. **Given** a schedule "Nightly — departments" daily at 02:00 with retention 30, **When** the time passes, **Then** one archive is written at `<destination prefix>/<schedule prefix or slug>/<UTC timestamp>.zip` and run history shows start time, duration, path, size and outcome.
2. **Given** a schedule with no collections, **When** an admin creates it, **Then** it backs up every non-personal collection including private ones; **When** a non-admin tries to create it, **Then** it is refused.
3. **Given** more archives than the retention count, **When** a run succeeds, **Then** the oldest archives of that schedule beyond the count are deleted and no other files are touched.
4. **Given** a run is in progress, **When** someone clicks Run now again, **Then** no second run starts and a toast says so.
5. **Given** the creator has left, been suspended or lost access, **When** the next run is due, **Then** the schedule still runs and includes pages added since it was created.
6. **Given** a paused schedule, **When** a run would be due, **Then** history records "Skipped because paused".
7. **Given** a run fails three times in a row, **When** the third failure occurs, **Then** the creator (if still active) and workspace admins receive an email and an in-app notification.
8. **Given** an archive would exceed the configured maximum archive size, **When** the run executes, **Then** it fails with a clear message naming the limit.

---

### User Story 3 - Restore in place without breaking links (Priority: P1)

A collection manager (or admin) opens **Collection → ⋯ → Restore from backup**, picks a destination, sees archives newest first (schedule name, size, time), picks one and chooses **Restore in place**. Pages are matched by their original page id: existing pages are updated to the archived title, content and position as a new revision (undoable per page); deleted pages are brought back with original id and URL; pages missing entirely are recreated with original id and URL; pages created after the archive are untouched. Attachments whose id still exists are reused rather than re-uploaded. Progress is shown and a summary with a link to the collection is given at the end.

**Why this priority**: Broken links after restore are the headline pain (11 of 58 tickets); this is what differentiates the feature from a plain export.

**Independent Test**: Back up a collection, bulk-delete its pages, restore in place, and confirm pages return at the same URLs, links/mentions/stars from other documents work, edited pages gained a revision, and newer pages remain.

**Acceptance Scenarios**:

1. **Given** 300 pages deleted after Monday's archive, **When** the manager restores in place, **Then** all 300 return with original ids and URLs and inbound links work.
2. **Given** a page edited since the archive, **When** restored in place, **Then** it shows the archived version as a new revision and the later version remains in history.
3. **Given** a page created after the archive, **When** restoring in place, **Then** it is not modified or removed.
4. **Given** an archive attachment whose id still exists, **When** restoring, **Then** the existing attachment is linked to the page and not uploaded again; missing attachments are uploaded from the archive.
5. **Given** a restore is running, **When** the user watches the dialog, **Then** it shows pages restored and attachments restored, and ends with a summary and link.
6. **Given** the target is chosen in the dialog, **When** the archive's original collection still exists, **Then** it is the default target.

---

### User Story 4 - Restore as a new collection or from an uploaded zip (Priority: P2)

Members who can create collections, and admins, can restore an archive as a new collection (new page ids, as today's JSON import). They can also upload a zip, including one produced by Settings → Export → JSON. Archives without a manifest are accepted and labelled "Created outside Scheduled Backups".

**Why this priority**: Covers safe "restore alongside" and pre-existing exports, but the headline value is in-place restore.

**Independent Test**: Upload a zip from the existing JSON export, restore as new collection, confirm the collection appears with the label shown in the dialog.

**Acceptance Scenarios**:

1. **Given** a scheduled-backup archive, **When** restored as new collection, **Then** a new collection with new page ids is created and progress and summary are shown.
2. **Given** a zip from Settings → Export → JSON, **When** uploaded, **Then** the dialog marks it "Created outside Scheduled Backups" and restore proceeds.

---

### User Story 5 - Trust the archive (Priority: P2)

Each archive written by a run carries a signed manifest listing every file with its checksum. Before any restore, the signature and every checksum are verified; on mismatch the restore stops with "This archive was changed after it was created" and nothing is written.

**Why this priority**: Required by the "archives you can trust" goal; auditors and security teams expect it.

**Independent Test**: Modify one file inside a stored archive and attempt restore; confirm refusal with no data change.

**Acceptance Scenarios**:

1. **Given** an untouched archive, **When** restored, **Then** verification passes and the run records it as verified.
2. **Given** a modified file, a modified manifest, or an archive from a different workspace, **When** restore starts, **Then** it stops with the message above and nothing is written.
3. **Given** an archive that contains only part of the manifest/signature pair, **When** restore starts, **Then** it is treated as tampered, not as "created outside".

---

### User Story 6 - Teams run their own backups (Priority: P2)

Collection managers (while the workspace setting **Collection managers can set up backups** is on, default on) add destinations and schedule the collections they manage. Co-managers of collections in a schedule can maintain it together (timing, retention, pause/resume, run now, delete), as in the Litigation example. Members, viewers and guests see "Last backed up …" on the Overview tab of a collection that is in a schedule.

**Why this priority**: Removes IT as a bottleneck, but depends on the P1 stories.

**Independent Test**: As a manager, create a destination and schedule for a managed collection; as a co-manager, move it to Sunday; as a viewer, see the last-backed-up time and no backup settings.

**Acceptance Scenarios**:

1. **Given** the toggle is off, **When** a collection manager (non-admin) opens settings, **Then** they cannot see or use destinations or create schedules.
2. **Given** a manager of Litigation Templates and a schedule that also contains Litigation, **When** they edit timing or retention, **Then** it is saved.
3. **Given** a viewer or guest, **When** they open Settings, **Then** no backup settings appear.
4. **Given** a successful run, **When** a user views a covered collection's Overview, **Then** "Last backed up" updates without a reload.

---

### User Story 7 - Workspace and operator controls (Priority: P3)

Admins turn scheduled backups on or off and toggle collection-manager access. Self-hosted operators can disable the feature entirely. Hourly schedules are Enterprise-only on cloud, and availability on cloud follows plan and beta flag. Backup and restore actions are recorded in the audit/event log (secrets never logged) and key metrics are emitted.

**Why this priority**: Governance and rollout; valuable but not needed for first use.

**Independent Test**: Disable the feature with the operator setting and confirm backup UI and endpoints are unavailable and no scheduled runs start.

**Acceptance Scenarios**:

1. **Given** the operator disabled backups, **When** any user opens the app, **Then** no backup UI is offered, requests are refused and no schedule runs.
2. **Given** a non-Enterprise cloud workspace, **When** a user selects Hourly, **Then** it is unavailable.
3. **Given** any create/update/delete/run/restore action, **Then** an event is recorded with actor, IP and changed fields, excluding secret values.

### Edge Cases

- Daylight-saving transitions: a daily 02:30 schedule on a day without 02:30 runs once that day; a repeated hour does not cause a second run.
- Instance down or workers busy at the due time: the missed run starts when available, and at most one catch-up run happens per schedule (not one per missed slot).
- Destination becomes unreachable or credentials revoked: run fails with the provider's error, previous archives are untouched, retention is not applied.
- A collection in a schedule is deleted or archived: the run continues with the remaining collections and notes it; if none remain, the run fails with a clear message.
- Include attachments off: archives contain no attachment files; restore reports attachments that could not be restored.
- Two schedules sharing a destination: each folder is distinct (see FR-013) and retention never touches another schedule's archives.
- Archive over the entry-count or size limits when restoring: restore refuses with a clear message before writing.
- Restore interrupted midway (worker restart): it can be retried safely; already-restored pages are not duplicated.
- Same page id exists in a different collection or workspace at restore time (see FR-024).
- Restore in place where the page tree position refers to a parent that no longer exists: the page is placed at the top level of the target collection and reported.
- Secret key rotation of the instance: archives signed before rotation fail verification; the message distinguishes this from a modified file where possible.
- Deleting the schedule: its existing archives remain in the destination; they are not deleted.
- Very large archives (40 GB): restore streams and does not require holding the archive in memory.

## Requirements *(mandatory)*

### Functional Requirements

**Destinations**

- **FR-001**: A destination MUST have a name, provider (Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage, MinIO, Other S3-compatible), endpoint, region, bucket, optional path prefix, path-style switch, and optional access key id and secret access key.
- **FR-002**: Choosing a provider MUST only pre-fill the endpoint and path style; the endpoint MUST remain editable. Any S3-compatible service MUST work, including account-specific R2 endpoints, Wasabi regions and plain-`http` private-network endpoints (subject to FR-005).
- **FR-003**: Check connection MUST run write, list, read-back and delete steps in order, show each result, allow a limit of 20 seconds per step, and on failure show the HTTP status and the storage service's response body. It MUST also work on unsaved settings from the Add form.
- **FR-004**: The response body shown on failure MUST be capped in length, shown as plain text (never rendered as markup), and MUST NOT include any credentials.
- **FR-005**: Endpoints MUST respect the instance's existing outbound-request protections: private or internal addresses are accepted only where the instance operator has allowed such addresses (always the case for self-hosted private-network storage the operator permits). On Outline cloud, endpoints that resolve to internal or link-local addresses MUST be refused.
- **FR-006**: Access key id and secret MUST be optional only where the instance operator has enabled use of the server's default credential chain (environment, instance profile, role). On Outline cloud, keys are required, so no destination can use Outline's own cloud identity. Even where permitted, a destination MUST NOT point at the instance's own file-storage bucket.
- **FR-007**: Destinations MUST belong to the workspace. Everyone allowed to set up backups MUST see all of the workspace's destinations and be able to use any, each schedule with its own folder.
- **FR-008**: When editing a destination, an empty secret field MUST keep the saved secret. Secrets MUST be stored encrypted and MUST NOT be returned in clear text by any interface, including the programmatic one; the interface shows only a masked hint (last four characters of the key id) and whether a secret is set, plus a non-reversible fingerprint so external tooling can detect changes.
- **FR-009**: A destination MUST be deletable only when no schedule uses it. Editing or deleting a destination is limited to admins and the person who added it.
- **FR-010**: Prefixes MUST be validated: no leading slash handling surprises, no `.` or `..` segments, and a reasonable length limit.

**Schedules**

- **FR-011**: A schedule MUST have a name, list of collections, destination, optional extra folder, frequency (hourly; daily at an hour; weekly on a weekday and hour, in the workspace time zone), retention 1–365, and Include attachments (default on).
- **FR-012**: A schedule with no collections MUST back up every non-personal collection including private ones. Only admins can create or convert a schedule to whole-workspace.
- **FR-013**: Within one destination, each schedule MUST have its own folder (extra prefix or name-derived slug); creating or editing a schedule whose folder equals or is nested inside another schedule's folder in the same destination MUST be refused.
- **FR-014**: Schedules MUST belong to the workspace and continue running regardless of the creator's status. Each run MUST capture the full current content of its collections.
- **FR-015**: Admins, and anyone who manages at least one collection in the schedule, MUST be able to edit, pause, resume, run now and delete it. A non-admin editor MAY add or remove only collections they manage, and MAY NOT remove collections they do not manage. A non-admin editor MAY change the destination or folder only if they manage every collection in the schedule. This preserves the rule that nobody gains read access to a collection (as a copy in a bucket they choose) that they could not otherwise manage.
- **FR-016**: Creating a schedule as a non-admin MUST require managing every selected collection and a destination they can use.
- **FR-017**: Run now MUST start immediately; at most one run per schedule may be in progress; a duplicate request MUST be ignored with a visible notice.
- **FR-018**: After a successful run, archives beyond the retention count MUST be deleted oldest first, limited to files in the schedule's own folder that match the archive naming pattern. Failed runs MUST NOT trigger deletion.
- **FR-019**: Run history MUST show start time, duration, archive path, size and outcome (Complete; Failed with the provider's error; Skipped because paused), retained for 90 days, readable by those who may view the schedule.
- **FR-020**: After three consecutive failures, the schedule's creator (if still an active member) and workspace admins MUST receive an email and an in-app notification; notification repeats MUST NOT occur for every further failure in the same streak.

**Archive format and integrity**

- **FR-021**: Archives MUST be zip files in the existing JSON export format (version 2) containing, per collection, its document structure, pages (with page id and URL id) and attachment records (with attachment id), plus the attachment files when included.
- **FR-022**: Archive path MUST be `<destination prefix>/<schedule prefix or slug>/<UTC timestamp>.zip`.
- **FR-023**: Each archive MUST include a manifest (workspace id, schedule id, run time, path and SHA-256 of every file) and a signature over it, made with a key specific to the workspace and bound to a server-side secret. Restore verification MUST check the signature, the workspace id, and every checksum, and MUST also detect files present in the archive but not listed.

**Restore**

- **FR-024**: Restore in place MUST match pages by page id within the actor's workspace only. Existing pages are updated (title, content, position) as a new revision; deleted pages (in trash or, where the record remains, permanently deleted) are brought back with original id and URL id; absent pages are created with them; pages created after the archive are untouched. A matched page currently in a different collection MUST be moved into the target only if the actor may manage that collection; otherwise it is skipped and reported. A page id belonging to a different workspace MUST never be read or changed and MUST be reported as skipped.
- **FR-025**: Attachments whose id still exists in the same workspace MUST be reused and linked; others MUST be uploaded from the archive, with references in content rewritten accordingly. An attachment id existing in another workspace MUST be treated as not found.
- **FR-026**: Restore as new collection MUST create a new collection with new ids as the current JSON import does.
- **FR-027**: Restore MUST be refused when verification fails (FR-023), with the message "This archive was changed after it was created" and no changes made. Archives without a manifest and signature MUST be restorable and labelled "Created outside Scheduled Backups"; archives with only one of the two MUST be refused as modified.
- **FR-028**: The archive browser MUST list archives under the destination's prefix newest first with schedule name, size and time. Non-admins MUST see only archives of schedules in which they manage at least one collection (and only that collection's content is restorable by them); admins see all. A restore request for an archive key outside the destination's prefix MUST be refused.
- **FR-029**: Uploaded archives MUST be accepted for restore, subject to the same entry-count, size and integrity limits as other imports.
- **FR-030**: Permissions: restore as new collection requires admin or ability to create collections; restore in place requires admin or Manage on the target collection. Viewers and guests never see backup settings.
- **FR-031**: Restore MUST run in the background, report progress (pages and attachments restored, items skipped), and end with a summary and a link to the collection. Each restored page MUST generate a revision and the same update/restore notifications as a manual action, so collaboration, search and subscribers stay current. A restore interrupted midway MUST be safely retryable.
- **FR-032**: Restore runs MUST be recorded in history, including who started them and whether the archive was verified.

**Workspace, operator and rollout**

- **FR-033**: Admins MUST be able to enable or disable scheduled backups and toggle **Collection managers can set up backups** (default on). Operators MUST be able to disable the feature instance-wide (default enabled on self-hosted). On cloud, availability follows a per-workspace flag during beta, then plan (Business and Enterprise); hourly is Enterprise-only.
- **FR-034**: Disabling backups MUST stop scheduled runs without deleting configuration, history or archives.
- **FR-035**: A maximum archive size (default 20 GB, operator-configurable) MUST cap a run, failing it with a clear message.
- **FR-036**: Create, update, delete, run and restore actions MUST be recorded as events with actor, IP and changed fields, excluding secrets. Metrics MUST cover run outcomes, duration, archive size, restore duration and Check connection failures by provider.
- **FR-037**: Run and restore history rows MUST be removed after 90 days; archives in the customer's bucket are never removed by that cleanup.
- **FR-038**: Collections in a schedule MUST show "Last backed up …" on Overview to anyone who can view that collection, updating live after runs.
- **FR-039**: Backups MUST only ever be written to destinations configured by the workspace; no backup traffic uses Outline's own storage or cloud accounts.
- **FR-040**: Backup runs MUST NOT depend on any individual user's access, but MUST be restricted to the workspace of the schedule and to the collections the schedule lists.

### Key Entities

- **Backup destination**: workspace-owned connection to a bucket (provider, endpoint, region, bucket, prefix, path style, credentials, last check result, who added it).
- **Backup schedule**: workspace-owned plan (name, collections or whole workspace, destination, folder, frequency, retention, include attachments, paused state, last run, creator).
- **Backup run**: one backup or restore execution (type, schedule, starter, archive key, size, state, error, verification status, timestamps, progress counts).
- **Archive**: a zip in the destination containing collection data, attachment files, a signed manifest.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An admin can connect and verify a destination in under 3 minutes without help.
- **SC-002**: A first scheduled backup can be configured in under 2 minutes after a destination exists.
- **SC-003**: 95% of scheduled runs complete successfully; median run time is under 3 minutes for workspaces under 5 GB.
- **SC-004**: After restoring in place, 100% of restored pages keep their original URLs and every pre-existing link, mention, star and pin to them works.
- **SC-005**: A tampered archive is refused 100% of the time with no data written.
- **SC-006**: No user can obtain, through scheduling or restoring, content of a collection they could not read or manage before (verified with permission tests for every action).
- **SC-007**: No secret value or credential appears in any interface response, log or event record.
- **SC-008**: Restoring a collection of 300 pages takes under 10 minutes, and a 40 GB archive with mostly unchanged attachments completes without re-uploading existing attachments.
- **SC-009**: 20% of Business and Enterprise workspaces have an active schedule 60 days after GA; 30% of reporting self-hosted instances within 90 days.
- **SC-010**: Support tickets about restores with broken links drop to zero over the two quarters after GA.

## Assumptions

- Existing JSON export and import capabilities, scheduled-job runner and file-storage connection code are reused; this spec describes behavior, not construction.
- **Deviation from the PRD (credentials):** the PRD allows empty keys to use the server's default credentials everywhere. On cloud that would act as Outline's own cloud identity, contradicting goal G4, so this is limited to self-hosted instances where the operator enables it.
- **Deviation from the PRD (secrets in API):** the PRD returns secret keys from list/info for Terraform drift detection. Secrets are never returned; a fingerprint supports drift detection instead.
- **Deviation from the PRD (editing):** adding collections and changing destinations on shared schedules is limited as in FR-015, so the "editor can see" collection picker is narrowed to collections the editor manages.
- **Deviation from the PRD (restore scope):** non-admins only see and restore content they manage, and matching by page id never crosses workspaces (FR-024, FR-028).
- Open question 1 (personal collections in whole-workspace schedules): not included in this release.
- Open question 2 (SFTP before Google Drive) and 3 (tiered retention): out of scope; retention is a simple count.
- Open question 4: "Last backed up" is visible to anyone who can view the collection, including viewers and guests, as the persona table states.
- Time zone is the workspace's configured time zone; hours are whole hours.
- Operator's instance secret rotation invalidates earlier signatures; accepted limitation.
- Out of scope: incremental backups, non-S3 destinations, client-side encryption, single-revision restore.
- Schedules fire within 5 minutes of their due time.
- Milestone dates in the PRD are planning context and not requirements.
