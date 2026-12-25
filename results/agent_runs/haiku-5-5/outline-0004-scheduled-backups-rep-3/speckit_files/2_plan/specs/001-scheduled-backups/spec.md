# Feature Specification: Scheduled Backups

**Feature Branch**: `001-scheduled-backups` (not created; no git extension is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Scheduled Backups' (Draft v0.5, target release 1.16)."

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,
  you should still have a viable MVP (Minimum Viable Product) that delivers value.
-->

### User Story 1 - Connect off-site storage and verify it works (Priority: P1)

A workspace IT lead connects a storage location the organization owns (an Amazon S3 bucket, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage in interoperability mode, a self-hosted MinIO, or any other S3-compatible service). They can leave the access key empty when the Outline server already has storage permissions, so no long-lived key has to be created. Before saving, they run a connection check that proves Outline can write, list, read and delete a small test file, and any failure shows the storage service's own explanation.

**Why this priority**: Nothing else in the feature works without a destination. It is also the first thing design partners need to approve for auditing and security reviews.

**Independent Test**: Can be fully tested by adding a destination with valid settings, running the connection check, and confirming four passing steps; then repeating with a wrong secret and confirming the failure shows the provider's error text.

**Acceptance Scenarios**:

1. **Given** an admin on the Backups settings page, **When** they choose a provider, the endpoint and addressing style are pre-filled, but the endpoint remains editable, **Then** they can save a destination with a bucket, region, optional folder prefix, and either access credentials or no credentials.
2. **Given** a destination with no access credentials and a server that has storage permissions, **When** the connection check runs, **Then** all four steps (write test file, list folder, read test file back, delete test file) show success without any key being entered.
3. **Given** a destination with an incorrect secret, **When** the connection check runs, **Then** the failing step shows the HTTP status and the storage service's response text unchanged.
4. **Given** a destination saved with a secret, **When** someone edits only the folder prefix and leaves the secret field empty, **Then** the saved secret is kept and the change is saved.
5. **Given** a destination that a schedule uses, **When** someone tries to delete it, **Then** deletion is refused with an explanation naming the schedules that use it.

---

### User Story 2 - Automatic scheduled backups of collections or the whole workspace (Priority: P1)

A workspace admin, or a collection manager for their own collections, creates a named schedule that backs up one or more collections, or the whole workspace, to a destination on a chosen frequency. The schedule keeps only the most recent archives it is told to keep, and the archives are complete, self-contained copies of the collections' content (pages, page structure and, by default, attachments) at the time of each run.

**Why this priority**: This is the core promise of the feature: a current off-site copy without anyone clicking anything. It is what auditors asked for and what the manual weekly export cannot provide.

**Independent Test**: Can be fully tested by creating a daily schedule for one collection with retention 2, running it several times with "Run now" or the timer, and confirming that each run produces one complete archive in the schedule's folder and that only the two newest remain.

**Acceptance Scenarios**:

1. **Given** a destination and a schedule for two collections with daily frequency at 02:00 and retention 30, **When** the scheduled time arrives, **Then** one archive containing both collections is written to the schedule's folder and the run is recorded as Complete with its size and duration.
2. **Given** a collection that gained sub-pages after the schedule was created, **When** the next run happens, **Then** the archive contains those pages.
3. **Given** a schedule with 30 archives retained and a 31st run completes successfully, **When** retention is applied, **Then** the oldest archive is deleted from the destination and no file outside the schedule's folder is touched.
4. **Given** a run that fails to upload, **When** it finishes, **Then** no existing archive is deleted and the run shows Failed with the storage service's error.
5. **Given** a schedule with no collections selected, created by an admin, **When** it runs, **Then** every collection in the workspace, including private collections but not personal collections, is included.
6. **Given** a run is already in progress for a schedule, **When** someone presses Run now, **Then** a second run does not start and a notice explains why.
7. **Given** a paused schedule, **When** its scheduled time arrives, **Then** no archive is written and the run history records the run as Skipped because paused.

---

### User Story 3 - Restore pages in place without breaking links (Priority: P1)

After a bulk delete or a bad edit, a collection manager picks an archive from a destination and restores a collection in place. Pages come back with their original addresses, so links, mentions, stars and pins that point at them keep working. Pages edited since the archive receive the archived version as a new revision, so each change can be undone from the page history. Pages created after the archive are left alone.

**Why this priority**: The second main complaint (from community threads and 11 of 58 support tickets) is that restoring a JSON export creates new pages and breaks every link. Without this, the backup is only half of the value.

**Independent Test**: Can be fully tested by creating a collection with pages, backing it up, deleting several pages (some permanently and some to trash), editing some, creating new ones, then restoring in place and confirming the original addresses resolve, edited pages have a new revision holding the archived content, deleted pages are back, and new pages are unchanged.

**Acceptance Scenarios**:

1. **Given** 300 pages were deleted after an archive was made, **When** the collection is restored in place from that archive, **Then** each page is back at its original address and its links from other pages resolve.
2. **Given** a page that still exists was edited after the archive, **When** the restore completes, **Then** the page shows the archived title, content and position in the collection, and its history contains a new revision that holds the archived version so the change can be undone.
3. **Given** a page created after the archive, **When** the restore completes, **Then** the page is unchanged.
4. **Given** a page that was moved to another collection after the archive, **When** restored in place into the archived collection, **Then** the page is moved back to the target collection at its archived position.
5. **Given** an attachment referenced by the archive that still exists in Outline, **When** the restore completes, **Then** the existing attachment is reused and not uploaded again.
6. **Given** an archive with attachments that no longer exist in Outline, **When** the restore runs, **Then** those attachments are uploaded from the archive and the page references are updated to the new copies.
7. **Given** a restore in progress, **When** it is running, **Then** progress shows pages and attachments restored, and the restore finishes with a summary and a link to the collection.

---

### User Story 4 - Practice groups run their own backups (Priority: P2)

Collection managers who are not workspace admins can set up destinations and schedules for the collections they manage, and collaborators who manage any collection in a schedule can keep that schedule running when the person who created it leaves. Admins can turn this ability off for the whole workspace so backups become an IT-only tool.

**Why this priority**: Law-firm and multi-team customers need team-level ownership, but the feature is useful to admins first, and team-level delegation adds permission complexity.

**Independent Test**: Can be fully tested by having a collection manager (non-admin) add a destination, create a schedule for their collection, have a second manager of the same collection edit its collections, then have the creator leave the workspace and confirm the schedule still runs. Then switch the workspace toggle off and confirm the manager can no longer add destinations or create schedules.

**Acceptance Scenarios**:

1. **Given** a collection manager with the workspace toggle on, **When** they add a destination and create a schedule for a collection they manage, **Then** both are saved and usable.
2. **Given** a schedule with collections A and B and two managers of A and B respectively, **When** either manager edits the schedule, pauses it, runs it or deletes it, **Then** the action succeeds.
3. **Given** the creator of a schedule has left the workspace, **When** the schedule's time arrives, **Then** it still runs.
4. **Given** the "Collection managers can set up backups" toggle is off, **When** a collection manager opens the Backups settings, **Then** they cannot add destinations or create schedules.
5. **Given** a manager of collection A, **When** they add collections to a schedule, **Then** the picker offers only collections they can see.

---

### User Story 5 - Restore as a new collection, upload an archive, and detect tampering (Priority: P2)

A member who can create collections can restore an archive as a brand-new collection, or upload an archive they downloaded earlier, including an archive made with the existing workspace JSON export. Before anything is written, Outline checks that the archive has not changed since it was created. Archives that cannot be verified, such as those from the existing export, can still be restored but are clearly labelled.

**Why this priority**: This covers the restore route for archives that are not in a destination and gives the integrity guarantee that auditors and the security team need. It is important but less urgent than in-place restore.

**Independent Test**: Can be fully tested by restoring an untouched archive as a new collection (confirming new identifiers), restoring an archive whose content has been altered (confirming it is refused and nothing changes), and restoring a plain export zip (confirming it works with the "Created outside Scheduled Backups" label).

**Acceptance Scenarios**:

1. **Given** an untouched archive, **When** it is restored as a new collection, **Then** a new collection is created with new page identifiers, as the JSON import does today.
2. **Given** an archive whose contents were changed after creation, **When** a restore is attempted, **Then** it stops with "This archive was changed after it was created" and nothing is written to Outline.
3. **Given** a zip made with the existing JSON export (no manifest), **When** it is uploaded and restored, **Then** the restore proceeds, the dialog labels it "Created outside Scheduled Backups", and the run is recorded as not verified.
4. **Given** an archive with a valid checksum list but a signature that does not match, **When** it is restored, **Then** the restore is refused.

---

### User Story 6 - See when a collection was last backed up and what happened to runs (Priority: P3)

Members of a collection that is in a schedule see when it was last backed up on its Overview page. Admins and schedule managers can see each schedule's run history (time, duration, archive path, size, outcome) for 90 days, and people who created a schedule or are workspace admins are told by email and in the app after three failed runs in a row.

**Why this priority**: Visibility and alerting make the feature trustworthy day to day and double as audit evidence, but the core backup and restore work does not depend on them.

**Independent Test**: Can be fully tested by running a schedule successfully, confirming the timestamp appears on the collection Overview, causing three consecutive failures, and confirming the notifications reach the creator and admins.

**Acceptance Scenarios**:

1. **Given** a collection in a schedule with a successful run 3 hours ago, **When** any member who can view the collection opens its Overview, **Then** they see "Last backed up 3 hours ago".
2. **Given** a schedule with run history, **When** an admin or schedule manager opens it, **Then** each run shows start time, duration, archive path, size and outcome, and runs older than 90 days are no longer listed.
3. **Given** a schedule whose last three runs failed, **When** the third failure is recorded, **Then** the creator and workspace admins receive an email and an in-app notification.

---

### Edge Cases

- A destination's bucket or folder becomes unreachable mid-run: the run ends as Failed with the storage error, existing archives are untouched, and the schedule is retried at its next scheduled time.
- Two schedules in the same destination use the same folder name: saving the second one is refused, so retention can never delete another schedule's archives.
- A run would exceed the maximum archive size set by the operator: the run fails before upload with a message stating the limit and the archive size.
- A restore is requested for an archive that has been deleted by retention between listing and starting: the restore fails with a clear message and writes nothing.
- An archive uploaded from another workspace is restored in place: the restore is refused if any page in the archive has an identifier belonging to a different workspace, and nothing is written.
- An in-place restore is started while a second restore of the same collection is running: the second restore waits or is refused with a message; the two never interleave.
- A page in the archive has been permanently deleted and its record no longer exists: it is recreated with its original identifier and address.
- An archive taken with "Include attachments" off is restored in place: pages are restored, attachments that still exist are kept, and attachments that were never part of the archive are untouched.
- A collection manager is removed from the collection they managed: they lose the ability to edit or run schedules that include it, but the schedules keep running.
- The workspace time zone changes: scheduled times move to the new time zone from the next run onwards.
- A zip that contains entries that are individually valid but together exceed the allowed total size or entry count is rejected before any content is written.
- A restore is started for an archive whose checksums match but whose manifest is missing a file: the file is treated as unverifiable and the restore is refused.

## Requirements *(mandatory)*

<!--
  ACTION REQUIRED: Requirements follow the PRD's functional requirements, numbered in this file.
  Where a PRD requirement is reproduced, its PRD number appears in parentheses.
-->

### Functional Requirements

**Destinations**

- **FR-001**: Admins and collection managers (while the workspace toggle allows it) MUST be able to add a destination with a name, a provider choice (Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage in interoperability mode, MinIO, or other S3-compatible), an endpoint address, a region, a bucket name, an optional folder prefix, an addressing style, and optional access credentials (PRD FR-1).
- **FR-002**: Choosing a provider MUST only pre-fill the endpoint and addressing style, and the endpoint MUST remain editable. Account-specific endpoints, provider regions and private-network addresses (for example, `http://minio.corp.internal:9000`) MUST be accepted, including plain `http` addresses (PRD FR-2).
- **FR-003**: The connection check MUST run four steps against a destination: write a small test file under the folder prefix, list the prefix, read the file back, and delete it. Each step MUST show success or failure. On failure the HTTP status and the storage service's response text MUST be shown unchanged (PRD FR-3).
- **FR-004**: Access credentials MUST be optional. When both are empty, Outline MUST use the credentials the Outline server already has for its own storage on the same cloud platform, so no long-lived key has to be issued for backups (PRD FR-4).
- **FR-005**: Destinations MUST belong to the workspace. Everyone who can set up backups MUST see all of the workspace's destinations and MUST be able to use any of them for their schedules, each with its own folder prefix (PRD FR-5).
- **FR-006**: When a destination is edited, an empty secret field MUST keep the saved secret. Secrets MUST be stored encrypted at rest and MUST never be shown again in full after they are saved (PRD FR-6; see Assumptions).
- **FR-007**: A destination MUST NOT be deletable while any schedule uses it (PRD FR-7).

**Schedules**

- **FR-008**: A schedule MUST have a name, a list of collections, a destination, an optional extra folder prefix, a frequency (hourly, daily at a chosen time, or weekly on a chosen day at a chosen time, in the workspace's time zone), a retention count from 1 to 365, and an "Include attachments" setting that is on by default (PRD FR-8).
- **FR-009**: A schedule with no collections selected MUST back up every non-personal collection in the workspace, including private collections. Only admins MUST be able to create such a schedule (PRD FR-9).
- **FR-010**: Schedules MUST belong to the workspace and MUST keep running when their creator leaves, is suspended or loses access. Each run MUST include the full current content of the selected collections at the time of the run (PRD FR-10).
- **FR-011**: Admins, and anyone who can manage at least one collection in a schedule, MUST be able to edit its name, timing, retention, destination, prefix and collections, pause and resume it, run it now, and delete it. The collection picker MUST only offer collections the editor can see (PRD FR-11).
- **FR-012**: Run now MUST start a run immediately, including for a paused schedule. A schedule MUST have at most one run in progress; a further request while one is running MUST be ignored with a notice (PRD FR-12).
- **FR-013**: After a successful run, the schedule's archives beyond its retention count MUST be deleted from the destination, oldest first. Only files in that schedule's own folder MUST be touched. Retention MUST NOT run after a failed run (PRD FR-13).
- **FR-014**: Each schedule MUST keep a run history for 90 days showing start time, duration, archive location, size, and outcome (Complete, Failed with the storage error, or Skipped because paused) (PRD FR-14).
- **FR-015**: After three consecutive failed runs, the schedule's creator and all workspace admins MUST receive an email and an in-app notification. A successful run resets the count (PRD FR-15).
- **FR-016**: A schedule's folder name MUST be unique within its destination. Saving a schedule whose folder would collide with another schedule's folder MUST be refused (see Assumptions).
- **FR-017**: Hourly schedules MUST only be available on Outline cloud's Enterprise plan. On self-hosted instances they MUST be available to all.

**Archives**

- **FR-018**: Each archive MUST be a zip file in the existing JSON export layout: a metadata file, one JSON file per collection with its document structure, pages, and attachment records, and the attachment files. Every page and attachment MUST keep its identifiers and page addresses so in-place restore can find them (PRD FR-16).
- **FR-019**: Archives MUST be stored at a path made of the destination folder, the schedule's folder name, and a UTC timestamp (PRD FR-17).
- **FR-020**: Each archive MUST include a manifest listing the workspace, the schedule, the run time, and, for every other file in the archive, its path and a cryptographic checksum. The manifest MUST carry a signature that only the Outline server can produce, keyed to the workspace (PRD FR-18).
- **FR-021**: An archive MUST NOT be written to a destination if it would exceed the operator-configured maximum archive size. The run MUST fail before upload with a message stating the limit and the archive size (PRD §12).

**Restore**

- **FR-022**: Restore from backup MUST list the archives in a chosen destination, newest first, showing schedule name, size, and time. Users MUST also be able to upload a zip archive, including one made with the existing workspace JSON export (PRD FR-19).
- **FR-023**: Restore MUST offer two modes: restore as a new collection, which creates new page identifiers as the JSON import does today; and restore in place, into a target collection chosen in the dialog, which defaults to the archive's collection when that collection still exists (PRD FR-20).
- **FR-024**: Restore in place MUST match pages by the identifier stored in the archive. A page that exists MUST be updated to the archived title, content and position in the target collection, as a new revision that can be undone from history. A page that was deleted (in trash or permanently) MUST be brought back with its original identifier and address. A page that no longer exists MUST be created with its original identifier and address. Pages created after the archive MUST be left alone (PRD FR-21).
- **FR-025**: In-place restore MUST refuse to write if any page identifier in the archive belongs to a different workspace, and MUST write nothing in that case.
- **FR-026**: Attachments in the archive whose identifiers still exist in Outline MUST be reused and linked, not uploaded again. Other attachments MUST be uploaded from the archive (PRD FR-22).
- **FR-027**: Before any content is written, the restore MUST check the manifest signature and every file's checksum. If either fails, the restore MUST stop with "This archive was changed after it was created" and write nothing (PRD FR-23).
- **FR-028**: Archives without a manifest MUST still be restorable and MUST be labelled "Created outside Scheduled Backups" in the dialog and in run history. Their run MUST be recorded as not verified (PRD FR-24).
- **FR-029**: Restores MUST run in the background and MUST show progress (pages and attachments restored) and finish with a summary and a link to the collection (PRD FR-25).
- **FR-030**: Each restored page MUST get a revision and MUST trigger the same change notifications as an ordinary edit, so collaborators and search see the restored content.
- **FR-031**: Before any archive is read, the restore MUST enforce limits on the number of entries, the total uncompressed size and the size of each entry. Limits MUST be enforced while reading, not after the content is buffered.

**Access and permissions**

- **FR-032**: Turning scheduled backups on or off for the workspace, and changing the "Collection managers can set up backups" setting, MUST be limited to workspace admins. The setting defaults to on.
- **FR-033**: When the setting is on, collection managers MUST be able to see and use destinations and add destinations. When it is off, only admins MUST be able to do so.
- **FR-034**: Edit or delete of a destination MUST be limited to admins and the person who added it.
- **FR-035**: Creating a schedule MUST be limited to admins (any collections or the whole workspace) and collection managers (collections they manage only).
- **FR-036**: Listing, uploading or restoring archive content MUST be limited to users who could read every collection in the archive, meaning admins or managers of every collection in it. Restore as new collection MUST NOT give anyone content from collections they could not read before (PRD G3; see Assumptions).
- **FR-037**: Restore in place MUST be limited to admins and managers of the target collection, in addition to FR-036.
- **FR-038**: Viewers, guests and other members who cannot manage a collection MUST NOT see backup settings, destinations, schedules or run history. They MUST see only the "Last backed up" time on the Overview of a collection in a schedule (PRD §5).

**Operations and rollout**

- **FR-039**: Scheduled backups MUST be available to Business and Enterprise plans on cloud at general availability, and to a limited set of workspaces during beta. Self-hosted instances MUST have backups enabled by default, and the operator MUST be able to disable them entirely (PRD §12).
- **FR-040**: The operator MUST be able to set the maximum archive size (default 20 GB) (PRD §12).
- **FR-041**: Scheduled runs MUST run without any user's session, so they keep working regardless of who is signed in (PRD §8.3).
- **FR-042**: Audit events MUST be recorded for destination, schedule and restore changes, with the actor, the time, the client address and the changed fields. Secrets MUST never appear in events or logs (PRD §13).
- **FR-043**: Metrics MUST be recorded for runs by outcome, run duration, archive size, restore duration, and connection-check failures by provider (PRD §13).

### Key Entities

- **Destination**: A named connection to storage the workspace owns. Has a provider, endpoint, region, bucket, optional folder prefix, addressing style, optional access credentials (secret stored encrypted), and the result of its last connection check. Belongs to the workspace.
- **Schedule**: A named, recurring backup plan. Has a list of collections (empty means whole workspace), a destination, a folder name, a frequency, a retention count, an attachments setting, and a paused state. Belongs to the workspace, not to a person.
- **Run**: One execution of a schedule or one restore. Records its type, the schedule it belongs to (if any), the person who started it (if any), the archive location, size, state, error, and whether the archive was verified.
- **Archive**: A zip file in a destination folder holding the content of a run. Contains the JSON export layout and, when written by a schedule, a signed manifest.
- **Manifest**: The index inside an archive listing the workspace, schedule, run time, and each file's checksum, plus the signature over it.

## Success Criteria *(mandatory)*

<!--
  ACTION REQUIRED: Define measurable success criteria.
  These must be technology-agnostic and measurable.
-->

### Measurable Outcomes

- **SC-001**: A workspace admin can connect a destination and see a passing connection check in under 5 minutes, without needing a long-lived access key when the server already has storage permissions.
- **SC-002**: 95% of scheduled runs complete successfully over a rolling 30-day period, measured across all active schedules.
- **SC-003**: A scheduled run for a workspace under 5 GB of content completes in under 3 minutes at the median.
- **SC-004**: After restoring 300 deleted pages in place, 100% of pages keep their original addresses, and every link that pointed at them before the deletion resolves again.
- **SC-005**: Pages restored in place that were edited after the archive are recoverable from their history in one step per page, and pages created after the archive are unchanged in 100% of tested cases.
- **SC-006**: Restoring an archive that has been altered after creation is refused in 100% of tested cases, and in those cases no content in the workspace changes.
- **SC-007**: Restoring a collection in place from an archive whose attachments mostly still exist reuses those attachments, and no attachment that still exists is uploaded again.
- **SC-008**: 30% of self-hosted instances that report usage data have at least one active schedule within 90 days of general availability.
- **SC-009**: 20% of Business and Enterprise workspaces have at least one active schedule 60 days after general availability.
- **SC-010**: Support tickets about restores that break links fall to zero in the two quarters after general availability.
- **SC-011**: No user who could not read a collection before the feature was used can read any of its content afterward, verified across all permission roles in the tests.

## Assumptions

The PRD leaves the following points open or answers them indirectly. Each decision below was made without asking, so each one can be changed in a later step.

- **Open questions in PRD §15 are decided as follows.** (1) Whole-workspace schedules exclude personal collections, as FR-009 states; the opt-in is not in this release. (2) No SFTP destination in this release, consistent with the non-goals. (3) Retention is a single count of archives, as FR-008 states; the daily-and-weekly tiers are not in this release. (4) The "Last backed up" time is visible to everyone who can view the collection, as §5 of the PRD states.
- **Destinations are S3-compatible only**, per the PRD's non-goals. Google Drive, Dropbox and SFTP are out of scope.
- **Secret keys are never returned by the API or shown in full in the UI.** PRD §10 asks that `list` and `info` return stored keys so Terraform can detect drift. Returning a secret to anyone who can set up backups would expose it to collection managers and to anyone with API access. This spec instead returns every non-secret setting, a flag that a secret is set, and its last four characters. Drift on secrets is detected by comparing those values. This is a deliberate deviation from the PRD and should be confirmed with the design partner and the security team.
- **Credentials when none are supplied** means the Outline server's own cloud identity. Outline runs this identity on all deployments. No extra network setup is assumed for private-network storage beyond what the server already has.
- **Private-network and plain-HTTP endpoints are allowed**, as the PRD requires for MinIO. Because a workspace admin can point a destination at any address the server can reach, cloud deployments may need an allow or deny policy for internal addresses. This is a planning risk, not a change to the requirements.
- **Archive access rule (FR-036) narrows the PRD's permission table.** The PRD allows members who can create collections to restore as a new collection. Because an archive may contain private collections that the member cannot read, this spec requires the restorer to be able to manage every collection the archive contains, or be an admin. Ordinary collection creation is unaffected.
- **Archive layout version.** The current JSON export writes format version 1, while the PRD refers to version 2. This spec does not depend on the number: archives written by this feature identify their layout version, and restore accepts both version 1 and version 2 archives.
- **Signing key lifetime.** The manifest signature is keyed to the workspace and to the server's secret. Rotating the server's secret makes existing signatures unverifiable, so restores of older archives would be refused. Operators must be told this in the documentation. An archive's checksums remain checkable without the key, but the signature does not.
- **Archive size default conflicts with a design partner.** The default maximum archive size is 20 GB (PRD §12), but Nordlicht Energie reports 40 GB archives. The operator can raise the limit, so the default stays, and Nordlicht must raise it on its self-hosted instance before its schedules run.
- **Restore in place of a page in another collection** moves that page back into the target collection at its archived position, rather than creating a copy. This follows the PRD's "identifiers are unique" rule.
- **Restore into a workspace from a different workspace** is refused in place (FR-025). Restores as a new collection may use an archive from another workspace, because they create new identifiers.
- **Concurrent restores** into the same collection are serialized, so two restores never interleave.
- **Schedule folder names** default to a slug of the schedule name and must be unique within a destination (FR-016).
- **Run now on a paused schedule** starts a run. Only scheduled runs that find a paused schedule are recorded as Skipped.
- **Time zone changes** take effect from the next scheduled run.
- **Attachments**: when "Include attachments" is off, the archive has no attachment files, and an in-place restore keeps existing attachments untouched.
- **Retention** deletes archives only after a successful run and only within the schedule's own folder.
- **Run history** keeps 90 days of records, consistent with the PRD.
- **Beta and rollout** use feature flags at the cloud level during beta, and general availability is planned for the 1.16 release. Self-hosted instances are on by default, which the operator can disable.
- **Dependencies**: existing JSON export and import behaviour, existing zip reading limits, existing attachment storage, and existing permissions for collections are reused. None of them is changed in its observable behaviour by this feature, except where an explicit requirement above says otherwise.
