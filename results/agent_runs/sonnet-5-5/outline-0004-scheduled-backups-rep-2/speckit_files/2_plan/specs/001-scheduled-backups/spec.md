# Feature Specification: Scheduled Backups

**Feature Branch**: `001-scheduled-backups`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Scheduled Backups (v0.5) — automatic off-site backups of collections or the whole workspace into customer-owned S3-compatible storage, with a restore that brings pages back with their original ids and URLs so links, mentions, stars and pins keep working."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a backup destination (Priority: P1)

An IT lead or collection manager connects the workspace to a bucket on S3-compatible storage (Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage, MinIO or any other compatible service). They enter the connection details, press **Check connection**, see each of four steps (write, list, read, delete) pass or fail, and save. The destination then appears in the picker for everyone allowed to set up backups.

**Why this priority**: Nothing else works without a destination, and a trustworthy connection check removes most of the support burden seen with export-to-S3 tickets.

**Independent Test**: Add a destination pointing at a test bucket, run Check connection, and confirm four ticks. Point it at a bucket with a bad key and confirm the failing step shows the storage service's HTTP status and response body.

**Acceptance Scenarios**:

1. **Given** a valid bucket and credentials, **When** the user runs Check connection, **Then** four steps (write, list, read, delete) show success and the temporary check file no longer exists in the bucket.
2. **Given** wrong credentials, **When** the user runs Check connection, **Then** the failing step shows the HTTP status and the service's response text, and the later steps are not reported as passed.
3. **Given** a provider is chosen from the list, **When** the form fills in the endpoint and path style, **Then** the user can still edit the endpoint (account-specific R2 endpoints, Wasabi regions, MinIO addresses).
4. **Given** an existing destination with a saved secret, **When** the user edits the prefix and leaves the secret field empty, **Then** the saved secret is kept.
5. **Given** a destination used by at least one schedule, **When** a user tries to delete it, **Then** deletion is refused with a message naming the dependency; with no schedules it is deleted.
6. **Given** any user, **When** they view a destination, **Then** secrets are never shown in full: only that a secret is set and its last four characters.

---

### User Story 2 - Schedule recurring backups (Priority: P1)

A user creates a schedule: a name, one or more collections (or, for admins, the whole workspace), a destination, an optional extra folder, a frequency (hourly, daily at a time, weekly on a day and time, in the workspace time zone), how many archives to keep (1–365), and whether to include attachments. Runs happen automatically, each producing one archive in the destination. Users can also run now, pause, resume, edit and delete.

**Why this priority**: This is the core value: an automatic, current, off-site copy with no one clicking anything.

**Independent Test**: Create a daily schedule for two collections, use Run now, and verify an archive appears in the destination and a run-history entry shows start time, duration, path, size and outcome.

**Acceptance Scenarios**:

1. **Given** a schedule with retention 30 and 31 archives in its folder after a successful run, **When** retention is applied, **Then** the oldest archive is deleted and nothing outside that schedule's own folder is touched.
2. **Given** a schedule with no collections, **When** an admin saves it, **Then** it backs up every non-personal collection including private ones; a non-admin is not allowed to create such a schedule.
3. **Given** a run is in progress, **When** someone presses Run now again, **Then** no second run starts and a notice says one is already running.
4. **Given** a paused schedule is due, **When** its time arrives, **Then** no archive is written and run history records "Skipped because paused".
5. **Given** the creator of a schedule has left, been suspended or lost access to the collections, **When** the schedule is due, **Then** it still runs and includes all current content of the selected collections, including pages added since the schedule was created.
6. **Given** a run fails three times in a row, **When** the third failure is recorded, **Then** the schedule's creator (if still active) and workspace admins get an email and an in-app notification.
7. **Given** a run's archive would exceed the configured size cap, **When** the run is executed, **Then** it fails with a clear message and no archive is left in the destination.
8. **Given** a run history older than 90 days, **When** cleanup occurs, **Then** those entries are removed.

---

### User Story 3 - Restore a collection in place without breaking links (Priority: P1)

After a bulk delete or a bad edit, a collection manager opens **Restore from backup** on a collection, picks a destination, sees archives newest first (with schedule name, size and time), picks one and chooses **Restore in place**. Pages come back with their original ids and URLs. Pages that still exist are updated to the archived version as a new revision (so each can be undone from history); deleted pages are brought back; pages created after the archive are left alone. Progress is shown and a summary with a link to the collection appears at the end.

**Why this priority**: This is the second half of the promise (restore puts things back). Eleven of 58 recent tickets are restores that broke links.

**Independent Test**: Back up a collection, delete several pages and edit others, restore in place, and confirm deleted pages return at the same URLs, edited pages have a new revision holding the archived content, and later-created pages are untouched.

**Acceptance Scenarios**:

1. **Given** pages deleted (in trash or permanently) after the archive, **When** restoring in place, **Then** each reappears with its original id and URL slug and links, mentions, stars and pins to it work again.
2. **Given** a page edited after the archive, **When** restoring in place, **Then** its title, content and position match the archive and a new revision records the change.
3. **Given** a page created after the archive, **When** restoring in place, **Then** it is unchanged.
4. **Given** an attachment in the archive that still exists in the workspace, **When** restoring, **Then** the existing attachment is reused and linked rather than uploaded again; missing attachments are uploaded from the archive.
5. **Given** a restore is running, **When** the user views it, **Then** they see counts of pages and attachments restored, and at completion a summary and a link to the collection.
6. **Given** a page id in the archive belongs to a different workspace, or to a collection the restorer does not manage, **When** restoring in place, **Then** that page is skipped, not modified, and listed in the summary as skipped.
7. **Given** a collaborator is editing an open page that is restored, **When** the restore applies, **Then** the collaborator's view and search results update as for any other edit.

---

### User Story 4 - Archives are verified before restore (Priority: P2)

Before any restore, the system verifies archives made by Scheduled Backups: the signature of the manifest and the checksum of every file. If anything does not match, the restore stops with "This archive was changed after it was created" and nothing is written. Archives without a manifest (manual JSON exports, archives from before this release) can still be restored, marked "Created outside Scheduled Backups".

**Why this priority**: Required for audit trust, but backups and restore are useful without it.

**Independent Test**: Alter one byte of a file inside a scheduled archive, try to restore, and confirm refusal with the message and no changes.

**Acceptance Scenarios**:

1. **Given** an untouched archive, **When** restoring, **Then** verification passes and the run records it as verified.
2. **Given** an archive with a modified file, a modified manifest, a bad signature, or a file present that the manifest does not list, **When** restoring, **Then** the restore stops with the message above and nothing is written.
3. **Given** an archive made for a different workspace, **When** it is restored, **Then** it is rejected.
4. **Given** a manual export zip without a manifest, **When** restoring as a new collection, **Then** it restores and is labeled "Created outside Scheduled Backups".

---

### User Story 5 - Restore as a new collection or from an uploaded archive (Priority: P2)

A member who can create collections restores an archive as a new collection (new page ids, as the existing JSON import does). They can pick the archive from a destination or upload a zip they downloaded, including zips from Settings → Export → JSON.

**Why this priority**: Gives a safe restore path when in-place is not wanted and covers pre-existing exports.

**Independent Test**: Upload a manual JSON export zip, restore as new collection, and confirm a new collection with the content appears.

**Acceptance Scenarios**:

1. **Given** an archive containing several collections, **When** a user restores as new collection, **Then** they choose which collection of the archive to restore.
2. **Given** a non-admin user, **When** the chosen archive collection is one they could not read in the workspace today (private to others, or no longer existing), **Then** the restore is refused and only admins can perform it.
3. **Given** an uploaded zip, **When** the restore runs, **Then** it uses the same checks and progress as a destination archive.

---

### User Story 6 - Teams manage their own backups (Priority: P2)

Collection managers (when the workspace allows it) connect destinations and schedule backups of the collections they manage, without involving IT. Co-managers of a shared schedule can maintain it together. Members, viewers and guests see "Last backed up 3 hours ago" on the Overview tab of a collection that is in a schedule, and nothing else.

**Why this priority**: Unlocks team-by-team adoption (Marlow & Finch, Nordlicht) but needs P1 pieces first.

**Independent Test**: As a manager of two collections, create a schedule; as manager of only one of them, change its timing and add a collection you manage; confirm both succeed and the second user cannot change its destination.

**Acceptance Scenarios**:

1. **Given** the toggle **Collection managers can set up backups** is off, **When** a non-admin opens backup settings, **Then** they see nothing and every backup API call is refused; existing schedules keep running.
2. **Given** a schedule with collections A (managed by Priya) and B (managed by Tom), **When** Tom edits it, **Then** he may change name, timing, retention, pause, resume, run now, add collections he manages, remove collections he manages; he may not change its destination or folder or delete it (see FR-017).
3. **Given** a viewer or guest, **When** they open any collection, **Then** they never see backup settings; they see only the "Last backed up" time if the collection is in a schedule.
4. **Given** an admin turns **Enable scheduled backups** off, **When** schedules come due, **Then** none run and the settings are read-only until re-enabled.

---

### Edge Cases

- Collection deleted, archived or made unavailable after being added to a schedule: the run backs up what remains and records the gap; if nothing remains the run fails with a clear message.
- Server downtime across a scheduled time: at most one catch-up run is made when service resumes, not one per missed slot.
- Daylight-saving changes in the workspace time zone: a daily run happens once per day at the chosen local hour; a nonexistent or repeated local hour does not produce zero or two runs.
- Two schedules with the same name or extra folder in the same destination: each schedule's archives are kept separate and retention never deletes another schedule's archives, including a schedule whose folder is nested inside another's.
- Folder or prefix containing path-traversal sequences, leading slashes or control characters: rejected on save.
- Destination goes away (bucket deleted, key revoked): runs fail with the provider's error; run history keeps it; three consecutive failures trigger notifications.
- Upload interrupted partway: no partial archive remains visible as a valid archive.
- Archive restored after the server signing secret changed: verification fails with a distinct message explaining the archive cannot be verified, and nothing is written.
- Archive is huge, has too many entries or expands beyond safe limits: restore stops before writing anything.
- Two restores targeting the same collection at once: the second waits or is refused with a notice.
- A restore is cancelled or fails midway: already restored pages remain valid, the summary lists what was and was not restored, and the run shows Failed with the reason.
- Attachments excluded from the schedule: restore keeps existing attachment references working where the attachments still exist, and reports unresolved ones.
- Whole-workspace schedule belonging to an admin who is later demoted: the schedule keeps running and only admins may edit it.
- Check connection stalls: each step times out after 20 seconds and reports a timeout.

## Requirements *(mandatory)*

### Functional Requirements

**Destinations**

- **FR-001**: Users allowed to set up backups MUST be able to create a destination with a name, provider (Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage, MinIO, Other S3-compatible), endpoint, region, bucket, optional path prefix, a path-style switch, and an optional access key id and secret.
- **FR-002**: Choosing a provider MUST only pre-fill endpoint and path style; the endpoint MUST remain editable. Plain `http` endpoints MUST be accepted for self-hosted instances.
- **FR-003**: **Check connection** MUST run four steps (write a small file under the prefix, list the prefix, read the file back, delete it), show each step's result, and on failure show the HTTP status and the storage service's response text, truncated to a safe size and displayed as plain text. It MUST also work on unsaved settings from the Add form, with a 20-second limit per step.
- **FR-004**: Destinations MUST belong to the workspace. Everyone who can set up backups MUST see all workspace destinations in the picker and be able to use any of them in their schedules, each with their own folder.
- **FR-005**: When editing a destination, an empty secret field MUST keep the saved secret.
- **FR-006**: A destination MUST be deletable only when no schedule uses it.
- **FR-007**: Only admins and the person who added a destination MAY edit or delete it.
- **FR-008**: Secret access keys MUST be stored encrypted and MUST NOT be returned in full by any interface, including the programmatic API, nor written to logs, events, run history or error messages. Interfaces return the access key id, the last four characters of the secret and whether a secret is set, so the settings can still be read back to detect configuration drift.
- **FR-009**: Using the server's own default credentials (no keys entered) MUST be available only where the instance operator has enabled it, which is intended for self-hosted instances; it MUST NOT be available on the shared cloud service, so that backups never use the service provider's own cloud accounts.
- **FR-010**: Endpoints MUST follow the instance's existing outbound-request restrictions: loopback, link-local, cloud-metadata and private-network addresses MUST be refused unless the operator has explicitly allowed them. Non-`http`/`https` schemes MUST be refused. On the cloud service, `https` is required.

**Schedules**

- **FR-011**: A schedule MUST have a name, a list of collections, a destination, an optional extra folder, a frequency (hourly; daily at a time; weekly on a day at a time) in the workspace time zone, a retention count of 1–365, and an **Include attachments** switch defaulting to on.
- **FR-012**: A schedule with no collections MUST back up every non-personal collection including private ones, and only admins MAY create or edit such a schedule.
- **FR-013**: Schedules MUST belong to the workspace and keep running if their creator leaves, is suspended or loses access. Each run MUST capture the full current content of the selected collections.
- **FR-014**: Scheduled runs MUST be performed by the system, not as any one user, but MUST be limited to exactly the collections the schedule lists (or the whole-workspace scope, admin-created only) within the schedule's own workspace.
- **FR-015**: Non-admins MUST be able to add to a schedule only collections they manage. The collection picker MUST show only collections the editor manages (admins: all non-personal collections).
- **FR-016**: Admins, and anyone who manages one of a schedule's collections, MUST be able to view it, rename it, change timing and retention, pause, resume, run now, and view its history.
- **FR-017**: Only admins, or a manager of *every* collection in a schedule, MAY change its destination or folder, or delete it. A non-admin who manages only some of the collections MAY remove from it only collections they manage, and MUST NOT see names, run archive paths or content of collections they cannot read beyond what they could already see.
- **FR-018**: **Run now** MUST start a run immediately; while a run is in progress for that schedule a second request MUST be ignored with a notice. A schedule MUST never have two runs in progress.
- **FR-019**: After a successful run, archives of that schedule beyond the retention count MUST be deleted oldest first, and only archives that this schedule created within its own folder MAY be deleted. Retention MUST NOT run after a failed run.
- **FR-020**: Run history per schedule MUST show start time, duration, archive path, size and outcome (Complete; Failed with the provider's error; Skipped because paused) and be kept for 90 days.
- **FR-021**: After three consecutive failures, the creator (if still an active member) and workspace admins MUST receive an email and in-app notification.
- **FR-022**: Schedules and destinations MUST NOT be creatable or runnable for workspaces where the feature is disabled; schedules of a disabled workspace MUST NOT run.

**Archive format and integrity**

- **FR-023**: Each archive MUST be a zip in the existing JSON export format carrying, for every collection, its document structure, pages (with their ids and URL slugs) and attachments (with their ids and files, unless attachments are excluded), at the same version the current JSON export uses.
- **FR-024**: Archives MUST be stored at `<destination prefix>/<schedule folder>/<UTC timestamp>.zip`, where the schedule folder is the extra folder or a slug of the schedule name that is unique among schedules in the destination.
- **FR-025**: Each archive MUST include a manifest listing the workspace id, schedule id, run time, and each file's path and SHA-256 checksum, plus a signature made with a key unique to the workspace and derived from the server's secret, so only this instance can produce valid signatures.
- **FR-026**: A single archive MUST NOT exceed a configurable size cap (default 20 GB); exceeding it fails the run with a clear message.

**Restore**

- **FR-027**: **Restore from backup** MUST be offered from a collection menu and from backup settings, and list archives under the chosen destination's prefix newest first with schedule name, size and time. Non-admins MUST see only archives of schedules that include a collection they manage; other archives are visible to admins only. Users MUST also be able to upload an archive, including zips from Settings → Export → JSON.
- **FR-028**: Two modes MUST exist: **Restore as new collection** (new ids, as the JSON import does) and **Restore in place** into a chosen existing collection, defaulting to the archive's collection when it still exists.
- **FR-029**: In place, pages MUST be matched by their archived id within the workspace: existing pages are updated to the archived title, content and position as a new revision; deleted pages (trashed or permanently deleted where the record remains) are brought back with the original id and URL slug; pages absent altogether are created with their original id and URL slug; pages created after the archive are left unchanged.
- **FR-030**: In place, a page whose id belongs to another workspace, or sits in a collection the restorer cannot manage, MUST be skipped and reported; restore MUST never modify content outside the restorer's authority. Archives for another workspace MUST be refused for in-place restore.
- **FR-031**: Attachments in the archive whose id still exists in the same workspace MUST be reused and linked; others MUST be uploaded from the archive. An attachment that belongs to another workspace MUST NOT be reused.
- **FR-032**: Before restoring an archive that has a manifest, the system MUST verify the signature and every file checksum, reject files not listed in the manifest, and on any mismatch stop with "This archive was changed after it was created" and write nothing.
- **FR-033**: Archives without a manifest MUST be restorable as a new collection and be labeled "Created outside Scheduled Backups". In-place restore of an archive without a manifest MUST be limited to admins.
- **FR-034**: Restore MUST run in the background, show progress (pages and attachments restored), and end with a summary (restored, skipped, failed) and a link to the collection. Each restored page MUST be recorded so collaborators, search and history update as for normal edits or restores.
- **FR-035**: Restore permissions: as new collection — admins and members who can create collections, limited for non-admins to collections of the archive they can read today (FR in User Story 5); in place — admins and managers of the target collection.
- **FR-036**: Restore MUST enforce limits on entry count, expanded size and total read size, and refuse archives exceeding them before writing anything.

**Access, configuration and observability**

- **FR-037**: Admins MUST be able to enable or disable the feature for the workspace and toggle **Collection managers can set up backups** (default on). Viewers and guests MUST never see backup settings.
- **FR-038**: Collection Overview MUST show "Last backed up <time>" to everyone who can view a collection that is in at least one schedule, updating live after a run; the time is that of the last successful run that included it.
- **FR-039**: Operators MUST be able to disable the feature for the whole instance. On cloud, the feature MUST be gated per workspace by plan, and hourly frequency MUST be limited to the Enterprise plan.
- **FR-040**: Creating, updating, deleting, running and restoring MUST be recorded as audit events with actor, address and changed fields, never including secrets. Metrics MUST be collected for run outcomes and durations, archive sizes, restore durations and Check connection failures by provider.
- **FR-041**: Folder, prefix and name inputs MUST be validated: no path traversal, no leading slash, bounded length.

### Key Entities

- **Backup destination**: A workspace-owned connection to an S3-compatible bucket (provider, endpoint, region, bucket, prefix, path style, credentials, last check result, who added it).
- **Backup schedule**: A workspace-owned recurring job (name, collections or whole workspace, destination, folder, frequency, retention, include attachments, paused state, last run).
- **Backup run**: One backup or restore execution (type, schedule, initiator if any, archive location, size, state, error, verification status, timestamps), retained 90 days.
- **Archive**: A zip of collections plus a signed manifest, stored in a destination.
- **Manifest**: Workspace id, schedule id, run time and per-file checksums with a signature.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can connect a destination and see a passing connection check in under 5 minutes.
- **SC-002**: A first schedule can be created in under 3 minutes.
- **SC-003**: At least 95% of scheduled runs complete successfully, and the median run for workspaces under 5 GB completes in under 3 minutes.
- **SC-004**: After restoring in place, 100% of restored pages keep their original URLs, and links, mentions, stars and pins pointing at them work without editing.
- **SC-005**: Restoring a 300-page collection in place completes with progress visible and a complete summary, with no manual fix-ups.
- **SC-006**: 100% of tampered archives (changed file, manifest, signature or extra file) are rejected before anything is written.
- **SC-007**: No user can read, back up, or restore content of a collection they could not already read or manage, verified through permission tests across every role.
- **SC-008**: No secret ever appears in any interface response, log or event.
- **SC-009**: 20% of Business and Enterprise workspaces have at least one active schedule 60 days after general availability; 30% of reporting self-hosted instances within 90 days.
- **SC-010**: Support tickets about restores breaking links drop to zero in the two quarters after general availability.

## Assumptions

- Decisions in this section resolve ambiguities or conflicts in the PRD without anyone available to confirm; they should be reviewed.
- **Secrets are not returned by the API (departs from PRD §10).** The PRD asks for list/info to return keys in full so a Terraform provider can detect drift, yet exposes them to every collection manager and contradicts the UI masking. This spec returns the access key id, the secret's last four characters and a "secret set" flag; drift detection can use those. A separate secrets-capable access path is out of scope.
- **Server default credentials are operator-gated and self-hosted only (departs from PRD FR-4).** On the cloud service the default credential chain belongs to the provider, which would violate "nothing uses Outline's own cloud accounts" and let any manager write to or probe resources with it. Halden's no-long-lived-keys requirement on cloud is therefore not met by this release; cross-account role assumption is a future option.
- **Endpoints obey existing outbound restrictions.** Allowing any endpoint with the response body shown verbatim would let managers probe internal services. Private-network MinIO works on self-hosted instances where the operator permits those addresses; the cloud cannot reach customers' private networks anyway.
- **Collection scope guards confidentiality (tightens PRD FR-11).** Managers add only collections they manage; changing destination or folder, and deleting, require managing every collection in the schedule or being an admin, so no manager can redirect another team's collection to storage of their choosing.
- **Archive visibility and restore scope are limited for non-admins**, so restore-as-new and the archive browser cannot be used to read collections the user could not read.
- **Restore is workspace-scoped.** The PRD says page ids are unique across the instance and matches on them; matching is additionally constrained to the same workspace and the restorer's authority.
- **Unsigned archives:** restorable as new collection by anyone allowed; in place only by admins, because a signature cannot protect them and an archive could be crafted or stripped of its manifest.
- Open question 1 (personal collections in whole-workspace schedules): excluded. Question 2 (SFTP): out of scope. Question 3 (daily/weekly retention tiers): out of scope; count-based only. Question 4 ("Last backed up" for viewers): shown to everyone who can see the collection, as in the PRD's persona table.
- Incremental backups, non-S3 destinations, client-side encryption and single-paragraph or revision restore remain out of scope.
- Backup content follows what the existing JSON export includes (for example it does not include comments or revision history beyond what that export already contains); drafts, archived and trashed pages follow the existing export behavior.
- Catch-up policy after downtime is one run; plan-gating and the cloud beta flag are decided by the platform team and do not change behavior on self-hosted instances.
- Dependencies: existing JSON export and import capabilities, the background job and scheduled-task infrastructure, and the existing file storage integration patterns.
