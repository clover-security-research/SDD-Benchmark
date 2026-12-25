# Feature Specification: Scheduled Backups

**Feature Branch**: `001-scheduled-backups` (spec directory name; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Scheduled Backups, Draft v0.5 (7 December 2026). Automatic off-site backups of collections and whole workspaces into S3-compatible storage the workspace owns, with schedules, retention, a signed archive format and restore that keeps page identifiers and URLs."

## User Scenarios & Testing *(mandatory)*

<!--
  User stories are ordered by priority. Each one can be built, tested and shipped on its own.
-->

### User Story 1 - Connect a storage destination and verify it (Priority: P1)

A workspace admin (or a collection manager, while the workspace allows it) connects an S3-compatible bucket the workspace owns. They enter the bucket details and, if they run Outline on a cloud instance with its own credentials, leave the access key fields empty. They run a connection check that writes a small test file, lists the folder, reads the file back and deletes it. Each step shows a pass or a failure, and a failure shows the reason the storage provider returned, unchanged.

**Why this priority**: Nothing else in the feature works without a destination, and the connection check is what lets people fix misconfigurations without asking IT or support. Support tickets show the provider's error text was the answer in most failed exports.

**Independent Test**: Add a destination against a test bucket, run the connection check and confirm four passing steps. Then point the same destination at a bucket with a wrong secret and confirm the failing step shows the provider's own error text.

**Acceptance Scenarios**:

1. **Given** an admin on the Backups settings page, **When** they choose a provider, which fills in the endpoint and addressing style, and then change the endpoint, **Then** the new endpoint is kept and used for the check.
2. **Given** a destination with no access key entered, **When** the connection check runs on a server that has credentials from its environment, **Then** the check passes without any key being stored.
3. **Given** a bucket that rejects the request, **When** the connection check runs, **Then** the failing step shows the status and the provider's response body as returned.
4. **Given** a saved destination, **When** someone edits only the folder prefix and leaves the secret field empty, **Then** the saved secret is kept and the check still passes.

---

### User Story 2 - Run scheduled backups of collections automatically (Priority: P1)

A collection manager or admin creates a named schedule for one or more collections (or, for admins only, the whole workspace), chooses a destination, a frequency in the workspace time zone, and how many archives to keep. From then on the system produces a complete archive at each due time without anyone clicking anything, uploads it to the destination, and removes the oldest archives beyond the retention count. Each run is recorded with its start time, duration, archive location, size and outcome.

**Why this priority**: This is the core promise of the feature: an off-site copy that exists without manual effort, which is what auditors asked for.

**Independent Test**: Create a daily schedule for two collections with retention 2, wait for or trigger three runs, and confirm that three archives were written, only the two newest remain in the destination folder, and each run is listed in history with an outcome.

**Acceptance Scenarios**:

1. **Given** a schedule with collections Engineering and Finance set to daily at 02:00, **When** 02:00 arrives, **Then** an archive containing all pages and attachments of both collections as they are at that moment is written to the destination and recorded as Complete.
2. **Given** a schedule with retention 30 and 31 archives in its folder, **When** a run completes successfully, **Then** only the newest 30 remain and the oldest archive is deleted.
3. **Given** a schedule with a provider that is unreachable, **When** a run starts, **Then** the run is recorded as Failed with the provider's error, no older archive is deleted, and no partial archive is left in the folder.
4. **Given** a schedule that is paused, **When** its due time arrives, **Then** no archive is written and the run history shows Skipped because paused.
5. **Given** a schedule with no collections selected, **When** an admin saves it, **Then** it backs up every collection in the workspace, including private collections, but not personal collections.
6. **Given** a schedule already running, **When** someone presses Run now, **Then** no second run starts and the user sees a notice that a run is already in progress.

---

### User Story 3 - Restore an archive as a new collection (Priority: P1)

A user who can create collections opens Restore from backup, chooses a destination and an archive (newest first, with schedule name, size and time), or uploads a zip they downloaded from Settings → Export → JSON. They choose "Restore as new collection". Outline checks the archive, then creates a new collection with its pages, using the same result the existing JSON import produces. Progress is shown and the summary links to the new collection.

**Why this priority**: Restoring is the reason a backup exists. A new-collection restore is the safe first form of restore, and it covers uploads of existing exports.

**Independent Test**: Make a backup of a collection, then restore it as a new collection and confirm the page count, titles and content match the archive, and the new collection is linked from the summary.

**Acceptance Scenarios**:

1. **Given** a valid archive in a destination, **When** the user restores it as a new collection, **Then** a new collection with all archived pages and attachments is created, and the summary links to it.
2. **Given** a zip downloaded from Settings → Export → JSON that has no manifest, **When** the user uploads it, **Then** the restore dialog marks it "Created outside Scheduled Backups" and the restore proceeds.
3. **Given** an archive whose contents were changed after it was written, **When** the user starts a restore, **Then** the restore stops with the message "This archive was changed after it was created" and nothing is written to Outline.

---

### User Story 4 - Restore in place without breaking links (Priority: P2)

After a bulk delete or a bad edit, a collection manager restores an archive into an existing collection. Pages that still exist return to the archived title, content and position, as a new revision they can undo. Pages that were deleted come back with their original web address. Pages created after the archive was made are left alone. Attachments that still exist are reused, so a 40 GB archive does not re-upload unchanged files. Every link, mention, star and pin that pointed to a restored page keeps working.

**Why this priority**: This addresses the most painful support tickets (restores that broke links), but it depends on the destination, scheduling and archive work above.

**Independent Test**: Back up a collection, delete half of its pages, edit some remaining pages, then restore in place. Confirm that deleted pages return with their original addresses, edited pages have a new revision holding the archived text, newer pages are untouched, and a link to a restored page still resolves.

**Acceptance Scenarios**:

1. **Given** a page that exists in the target collection, **When** the archive is restored in place, **Then** its title, content and position are set to the archived version as a new revision, and the user can revert from history.
2. **Given** a page that was deleted after the archive was made, **When** the archive is restored in place, **Then** the page returns with its original identifier and web address.
3. **Given** a page created after the archive was made, **When** the archive is restored in place, **Then** the page is unchanged.
4. **Given** an attachment in the archive that still exists in Outline, **When** the archive is restored, **Then** the existing attachment is linked and not uploaded again.
5. **Given** an archive page whose identifier belongs to a page in a collection the user cannot manage, **When** the archive is restored in place, **Then** that page is not read, changed or moved, and the summary reports it as skipped.

---

### User Story 5 - Keep archives trustworthy and access-limited (Priority: P2)

Every archive Outline writes carries a manifest listing its contents with checksums, signed by a key only the server holds. Before any restore writes data, Outline verifies the signature and every checksum. Backup settings, runs and restores are visible only to people who already have the right access: admins, collection managers for their own collections, and nobody else. Members, viewers and guests see only a "Last backed up" time on collections that are in a schedule.

**Why this priority**: Required for the auditors and for the security posture the feature must not weaken, but it is delivered alongside the stories above.

**Independent Test**: Tamper with one byte of an archive and confirm the restore stops before writing. Sign in as a viewer and confirm no backup settings are visible, while the collection overview shows the last backup time.

**Acceptance Scenarios**:

1. **Given** an archive whose manifest signature is valid and whose files match their checksums, **When** a restore starts, **Then** verification passes and the run is marked verified.
2. **Given** an archive with one altered file, **When** a restore starts, **Then** the restore stops before writing anything.
3. **Given** a viewer or guest, **When** they open a collection that is in a schedule, **Then** they see "Last backed up" with a time and no backup settings.
4. **Given** a destination with a saved secret, **When** any user views it after saving, **Then** the secret is shown only as its last four characters.

---

### User Story 6 - Delegated management and failure alerts (Priority: P3)

Admins can allow or disallow collection managers to set up backups. When allowed, a collection manager can add destinations, create schedules for the collections they manage, and edit or run schedules that include a collection they manage, so two practice heads can share a schedule. Schedules keep running after their creator leaves. If a schedule fails three runs in a row, its creator and the workspace admins receive an email and an in-app notification.

**Why this priority**: Makes the feature usable team by team, which the design partners asked for, but a single admin-managed schedule already delivers value.

**Independent Test**: As a collection manager, create a schedule and a destination for a collection they manage; then remove their access to the creator's account and confirm the schedule still runs. Force three consecutive failures and confirm one notification reaches the creator and each admin.

**Acceptance Scenarios**:

1. **Given** "Collection managers can set up backups" is off, **When** a collection manager opens Backups settings, **Then** they cannot add destinations or create schedules.
2. **Given** two managers of the same collection, **When** either edits the schedule's name or retention, **Then** the change is saved and visible to both.
3. **Given** a schedule whose creator has been removed from the workspace, **When** its next due time arrives, **Then** the run still happens.
4. **Given** a schedule whose third consecutive run fails, **When** the failure is recorded, **Then** the creator and every workspace admin receive an email and an in-app notification.

---

### Edge Cases

- What happens when a destination becomes unreachable during a run? The run is recorded as Failed with the provider's error, the partial file is removed, and retention does not run.
- What happens when a collection in a schedule is deleted before the next run? It is left out of the archive and the run completes. If no collection in scope remains, the run fails with a clear message.
- What happens when two schedules share a folder name prefix, such as `nightly` and `nightly-departments`? Retention only touches files in the schedule's exact folder.
- What happens when the server secret used to sign archives is rotated? Earlier archives fail verification, and restore stops with an explanation; the archives are not deleted.
- What happens when an archive is larger than the configured maximum size? The run fails before upload with a message naming the limit.
- What happens when an uploaded zip has a manifest that does not verify? It is treated as altered and the restore stops.
- What happens when an archive holds several collections and the user restores in place? The user chooses which archived collection supplies the pages; pages from the other archived collections are not restored.
- What happens when a page in the archive was permanently deleted and its identifier is now unused? It is recreated with its original identifier and web address.
- What happens when a page's identifier belongs to a page in another collection? See FR-027: the page is skipped and reported, never read or moved.
- What happens when a schedule is paused while a run is in progress? The current run finishes; the pause applies to the next due time.
- What happens when a collection manager's access to a collection is removed? The schedule keeps running; they can no longer edit it or add that collection.
- What happens when the feature is turned off for a workspace? Due runs stop; existing archives in destinations are not touched.

## Requirements *(mandatory)*

### Functional Requirements

**Destinations**

- **FR-001**: The system MUST let a workspace define destinations that store backups in S3-compatible object storage. A destination has a name, a provider label, an endpoint address, a region, a bucket, an optional folder prefix, an addressing style option, and optional access credentials.
- **FR-002**: Selecting a provider MUST only pre-fill the endpoint and addressing style. The endpoint MUST remain editable. Any S3-compatible service MUST be usable, including plain `http` addresses on a private network.
- **FR-003**: The connection check MUST run four steps against the destination (write a test file under the prefix, list the prefix, read the file back, delete the file), show each step's result, and on failure show the status and the storage provider's response body as returned, up to a bounded length.
- **FR-004**: When no access credentials are entered for a destination, the system MUST use the credentials already available to the server environment and MUST NOT require any stored key.
- **FR-005**: Destinations MUST belong to the workspace. Every user who can set up backups MUST see all of the workspace's destinations and be able to use any of them for their schedules.
- **FR-006**: When a saved destination is edited, an empty secret field MUST keep the saved secret.
- **FR-007**: A destination MUST NOT be deletable while any schedule uses it.
- **FR-008**: After a secret is saved, no interface or response MUST show more than its last four characters, and secrets MUST NOT appear in logs or audit events.

**Schedules**

- **FR-009**: A schedule MUST have a name, a list of collections, a destination, an optional extra folder name, a frequency (hourly, daily at a time, or weekly on a day at a time, in the workspace time zone), a retention count from 1 to 365, and an "Include attachments" setting that is on by default.
- **FR-010**: A schedule with no collections selected MUST back up every collection in the workspace, including private collections, but not personal collections. Only admins MUST be able to create such a schedule.
- **FR-011**: Schedules MUST belong to the workspace. They MUST keep running when their creator leaves, is suspended, or loses access.
- **FR-012**: Each run MUST include the full content of the selected collections as they are at run time, including pages and sub-pages added since the schedule was created.
- **FR-013**: Admins, and users who manage any collection in a schedule, MUST be able to edit its name, timing, retention, destination, folder, and collections, and to pause, resume, run or delete it. A non-admin editor MUST only be able to add collections they manage.
- **FR-014**: "Run now" MUST start a run immediately. A schedule MUST have at most one run in progress; a further request while a run is in progress MUST be ignored with a notice.
- **FR-015**: After a successful run, archives in the schedule's own folder beyond the retention count MUST be deleted, oldest first. No file outside that exact folder MUST be touched.
- **FR-016**: Each schedule MUST keep a run history for 90 days showing start time, duration, archive location, size, and outcome (Complete, Failed with the provider's error, or Skipped because paused).
- **FR-017**: After three consecutive failed runs of a schedule, the schedule's creator and all workspace admins MUST receive an email and an in-app notification.
- **FR-018**: A paused schedule MUST NOT start runs at its due times; each such time MUST be recorded as Skipped because paused.
- **FR-019**: Archives MUST be stored under the destination's prefix, then the schedule's folder name, then a file named with the UTC time of the run.

**Archive format and integrity**

- **FR-020**: An archive MUST be a zip file in the existing JSON export format (version 2): run metadata, one data file per collection with its structure, pages and attachments, and the attachment files. Every page MUST carry its identifier and web address slug, and every attachment its identifier. The same format MUST be accepted for upload from Settings → Export → JSON.
- **FR-021**: Each archive written by a schedule MUST include a manifest listing the workspace, the schedule, the run time, and every file in the archive with its path and checksum. The manifest MUST be signed with a key that only the server can produce, and the signature MUST be stored in the archive.
- **FR-022**: An archive MUST contain only the collections in its run's scope and their pages and attachments.
- **FR-023**: Before a restore writes anything, the system MUST verify the manifest signature and every checksum. On mismatch the restore MUST stop with "This archive was changed after it was created" and write nothing.
- **FR-024**: Archives without a manifest (zips from Settings → Export, or archives written before this feature) MUST be restorable. The restore dialog MUST mark them "Created outside Scheduled Backups" and record that they are not verified.

**Restore**

- **FR-025**: A restore dialog MUST list the archives in a chosen destination, newest first, with schedule name, size and time, and MUST let the user upload an archive instead.
- **FR-026**: Two restore modes MUST be offered: "Restore as new collection", which creates a new collection with new page identifiers in the same way the existing JSON import does, and "Restore in place", which restores into an existing collection chosen in the dialog. The default target for in-place restore MUST be the archive's collection when it still exists.
- **FR-027**: In-place restore MUST NOT read, change, move or delete any page that belongs to a collection other than the target collection, and MUST NOT restore a deleted page whose last collection is not the target. Such pages MUST be skipped and reported in the summary.
- **FR-028**: In-place restore MUST match pages by their archived identifier and then:
  - update a page that exists in the target collection to the archived title, content and position, as a new revision the user can revert;
  - bring back a page that is in the trash of the target collection with its original identifier and web address;
  - recreate a page that no longer exists, with its original identifier and web address;
  - leave pages created after the archive was made unchanged.
- **FR-029**: When an archive holds several collections and the user restores in place, the user MUST choose which archived collection supplies the pages.
- **FR-030**: An attachment in the archive whose identifier still exists MUST be linked to the restored page and not uploaded again, but only when that existing attachment belongs to a page in the target collection or in this restore. Otherwise the attachment MUST be uploaded from the archive.
- **FR-031**: Restored pages MUST create a revision and appear to collaborators and search as ordinary changes.
- **FR-032**: Restores MUST run in the background, show progress (pages and attachments restored), and finish with a summary that links to the collection and lists skipped pages.
- **FR-033**: A restore MUST be refused for an archive larger than the configured maximum size, with a message that names the limit.

**Access and settings**

- **FR-034**: Admins MUST be able to turn scheduled backups on or off for the workspace, and to turn "Collection managers can set up backups" on or off. The second setting MUST default to on.
- **FR-035**: Members, viewers and guests MUST see a "Last backed up" time on the overview of a collection that is in a schedule, and MUST NOT see any other backup setting, run or restore.
- **FR-036**: Creating, changing, deleting, running and restoring MUST be recorded as audit events with the actor, the network address, and the names of the changed fields. Secret values MUST NOT be recorded.
- **FR-037**: Hourly schedules MUST be limited to Enterprise workspaces on the cloud service. Self-hosted instances MUST NOT have this limit.
- **FR-038**: Backups MUST be available to every workspace through a per-workspace feature flag on the cloud service. On self-hosted instances they MUST be on by default, and an operator MUST be able to turn them off for the whole instance.
- **FR-039**: A run whose archive would exceed the configured maximum size MUST fail before upload with a message that names the limit.

### Key Entities

- **Backup Destination**: A named, workspace-owned location in S3-compatible storage with its endpoint, bucket, folder prefix, and optional credentials (stored encrypted and never shown in full). Last check time and result are kept.
- **Backup Schedule**: A named plan that owns a set of collections (or the whole workspace), a destination, a frequency, a retention count, and a paused state. Belongs to the workspace, not to a person.
- **Backup Run**: One execution of a schedule or a restore, with its start time, duration, outcome, archive location, size, error and verification result. Kept for 90 days.
- **Archive**: A zip file in the JSON export format, with an optional signed manifest that lists its files and checksums.
- **Manifest**: The part of an archive that identifies the workspace, schedule and run time, lists every file with its checksum, and carries the signature.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 95% of scheduled runs finish with a complete archive and no manual step.
- **SC-002**: The median scheduled run finishes in under 3 minutes for workspaces with less than 5 GB of content.
- **SC-003**: After an in-place restore, 100% of restored pages keep their original web address, and links, mentions, stars and pins to them resolve without changes.
- **SC-004**: A user who misconfigures a destination can identify the cause from the connection check result alone, without contacting support, in at least 80% of cases.
- **SC-005**: Zero restores write any data from an archive whose signature or checksums do not match.
- **SC-006**: In access tests with a viewer, a guest, and a manager of a different collection, none can see the contents, settings, run history or restore results of a collection they could not already read or manage.
- **SC-007**: 20% of eligible Business and Enterprise workspaces have at least one active schedule 60 days after release.
- **SC-008**: Restores that break links in the support queue drop to zero in the two quarters after release.

## Assumptions

Decisions below were made without a human to answer questions. Each one can be revisited.

- **Open questions in the PRD (§15) are decided as follows.** Whole-workspace schedules do not include personal collections, with no per-owner opt-in in this release. SFTP and other destinations are out of scope. Retention is a single count only; daily-plus-weekly tiers are out of scope. The "Last backed up" time is visible to every user who can view the collection, including viewers and guests, because the time reveals nothing beyond what they can already see.
- **Secrets are never returned in full (deviates from PRD §10).** The PRD asks that destination reads return stored keys so Terraform can detect drift. Returning credentials to every user who can set up backups, including collection managers, conflicts with the access model. Drift detection uses the non-secret fields plus the masked last four characters.
- **Restore in place is scoped to the target collection (FR-027, FR-030).** The PRD's identifier matching would otherwise let an uploaded archive move pages from another collection. Restoring a page from another collection is treated as out of scope.
- **Collection managers can only add collections they manage to a schedule (FR-013).** The PRD's picker shows every collection the editor can see; this release limits additions to collections the editor manages, so a schedule cannot copy content the editor cannot manage into a destination.
- **Credentials come from the server environment when none are entered (FR-004).** Environment variables, instance profiles and workload identities are all accepted, as the PRD requires for cloud deployments.
- **Archive signing key is derived from the server secret.** Rotating the server secret makes older archives fail verification. Operators are expected to document this; archives are not deleted.
- **Pause does not stop a run in progress.** The pause applies from the next due time.
- **Plain `http` endpoints and private network addresses are accepted.** Workspace admins and collection managers can point a destination at any address the server can reach, which is required for on-premise object storage (PRD G5). The connection check returns provider response bodies to those users only, with the length bound in FR-003.
- **Time zone** for frequencies is the workspace's configured time zone; the default is UTC.
- **Retention is per schedule folder.** Counts apply to archives inside the schedule's own folder in one destination, not across destinations.
- **Feature availability.** Hourly frequency is restricted to Enterprise on the cloud service only. Feature flags follow the rollout plan in the PRD.
- **Uploaded zips** are accepted in the existing JSON export format and are never treated as verified.
- **Team/branch.** The spec directory is `specs/001-scheduled-backups`, numbered sequentially; no git branch was created because no `before_specify` hook is configured.
- Existing collection permissions, the existing JSON export and import pipeline, the existing cleanup and scheduled-task mechanisms, and existing document history are reused as they are.
