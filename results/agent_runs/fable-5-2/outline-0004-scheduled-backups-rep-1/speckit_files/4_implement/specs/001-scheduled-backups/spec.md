# Feature Specification: Scheduled Backups

**Feature Branch**: `001-scheduled-backups`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Scheduled Backups (Draft v0.5) — automatic, off-site backups of collections or the whole workspace into S3-compatible storage the customer owns, on an hourly, daily or weekly schedule with retention, and a restore that brings pages back either as a new collection or in place with their original ids and URLs, with signed archives so tampering is noticed."

## Overview

Workspaces get three connected capabilities:

1. **Destinations** — connect an S3-compatible bucket the workspace owns (Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage in interoperability mode, MinIO, or any other S3-compatible service).
2. **Schedules** — back up chosen collections, or the whole workspace, hourly, daily or weekly, keeping the last N archives.
3. **Restore** — pick an archive from a destination, or upload one, and restore it as a new collection or in place so pages keep their original ids and URLs and links, mentions, stars and pins keep working.

Archives use the existing JSON export format plus a signed manifest.

The PRD's goals are carried over unchanged: automatic off-site copies (G1), restore puts things back (G2), collections stay the unit of access (G3), your storage and your keys (G4), works with the storage customers already have (G5), archives you can trust (G6).

Where a detailed PRD requirement would have defeated one of those goals, this specification keeps the goal and adjusts the requirement. Every such adjustment is listed under [Deviations from the PRD](#deviations-from-the-prd) so reviewers can confirm or overturn it.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a storage destination (Priority: P1)

A workspace admin, or a collection manager when the workspace allows it, connects a bucket the organisation owns so Outline has somewhere to write backups. They pick a provider, which pre-fills the endpoint and addressing style, enter the bucket, region, optional prefix and credentials, run **Check connection**, and save.

**Why this priority**: Nothing else in the feature works without a destination. It is also the first milestone in the PRD and can be shipped and tested behind the feature flag on its own.

**Independent Test**: Add a destination against a test bucket, run Check connection, see four passing steps, save, and confirm the destination appears in the destination picker for other people who can set up backups, without its secret being shown to anyone.

**Acceptance Scenarios**:

1. **Given** an admin on Settings → Backups → Destinations, **When** they pick a provider, **Then** the endpoint and addressing style are pre-filled and remain editable.
2. **Given** valid settings and credentials, **When** they click Check connection, **Then** Outline writes a small check file under the prefix, lists the prefix, reads the file back and deletes it, and shows a pass or fail for each of the four steps.
3. **Given** credentials the storage service rejects, **When** Check connection runs, **Then** the failing step shows the status and the reason returned by the storage service as plain text, and later steps are marked as not run.
4. **Given** a saved destination, **When** anyone views it in the app or reads it through the API, **Then** the secret access key is never returned, and the access key id is shown only by its last four characters to people who cannot edit the destination.
5. **Given** a saved destination with a secret, **When** its editor changes only the name or the prefix and leaves the secret field empty, **Then** the saved secret is kept.
6. **Given** a saved destination with a secret, **When** its editor changes the endpoint, bucket or access key id and leaves the secret field empty, **Then** the change is rejected with a message asking for the secret to be entered again.
7. **Given** an endpoint that resolves to a loopback, link-local, cloud metadata or other private address that the instance operator has not allowed, **When** the destination is checked, saved or used, **Then** no request is sent and the person sees that the address is not allowed.
8. **Given** a destination used by at least one schedule, **When** someone tries to delete it, **Then** deletion is refused and the schedules using it are named (only those the person may see; otherwise a count).
9. **Given** a member who manages no collection, a viewer or a guest, **When** they open Settings, **Then** no backup settings are shown and backup operations are refused.

---

### User Story 2 - Schedule automatic backups of collections (Priority: P1)

Someone who can set up backups creates a schedule: a name, the collections to back up, a destination, an optional folder, a frequency, how many archives to keep, and whether to include attachments. From then on archives appear in the bucket without anyone clicking anything, and old archives beyond the retention count are removed.

**Why this priority**: This is the core value of the feature (G1) and the audit evidence design partners asked for.

**Independent Test**: Create a daily schedule for two collections, use Run now, and confirm a single archive appears in the schedule's folder in the bucket containing exactly those two collections, a run history entry shows start time, duration, path, size and outcome, and the collections' Overview shows "Last backed up".

**Acceptance Scenarios**:

1. **Given** a collection manager, **When** they create a schedule, **Then** they can only select collections they manage, and an admin can select any non-personal collection.
2. **Given** a schedule that is due and not paused, **When** its time arrives, **Then** a run starts within 5 minutes and writes one archive containing the full current content of the selected collections, including pages added since the schedule was created.
3. **Given** a schedule whose creator has left, been suspended or lost access to a collection, **When** the schedule is due, **Then** it still runs.
4. **Given** a run in progress, **When** someone clicks Run now, **Then** no second run starts and they are told a run is already in progress.
5. **Given** a successful run and a retention count of N, **When** the run finishes, **Then** archives produced by this schedule beyond the newest N are deleted, oldest first, and no other object in the bucket is touched.
6. **Given** a paused schedule, **When** its time arrives, **Then** no archive is written and the run history records the run as skipped because paused.
7. **Given** a schedule whose runs have failed three times in a row, **When** the third failure is recorded, **Then** workspace admins and the schedule's creator (if still an active member who may still view the schedule) receive an email and an in-app notification.
8. **Given** a collection included in at least one schedule that has completed a run, **When** anyone who can view the collection opens its Overview, **Then** they see when it was last backed up and nothing else about the schedule or destination.
9. **Given** an archive that would exceed the instance's maximum archive size, **When** the run reaches the cap, **Then** the run fails with a clear message and no partial archive is left in the bucket.

---

### User Story 3 - Restore in place after content is lost (Priority: P1)

A collection manager whose collection lost pages opens the collection menu, chooses **Restore from backup**, picks a destination and an archive, and restores in place. Deleted pages come back at their original URLs, edited pages get a new revision with the archived version, and pages created since the archive are left alone.

**Why this priority**: This is the differentiating outcome of the feature (G2) and the direct answer to the support tickets about broken links.

**Independent Test**: Back up a collection, delete some pages, edit others and create one new page, then restore the archive in place and confirm the deleted pages return at their original URLs with inbound links working, edited pages have a new revision matching the archive with the earlier version still in history, and the new page is unchanged.

**Acceptance Scenarios**:

1. **Given** an archive of a collection and a page from it that still exists in the target collection, **When** restore in place runs, **Then** the page's title, content and position are set to the archived version as a new revision attributed to the person restoring.
2. **Given** a page from the archive that is in the trash and belonged to the target collection, **When** restore in place runs, **Then** it is brought back with its original id and URL.
3. **Given** a page from the archive whose id no longer exists anywhere on the instance, **When** restore in place runs, **Then** it is created in the target collection with its original id and URL.
4. **Given** pages in the target collection that are not in the archive, **When** restore in place runs, **Then** they are not changed.
5. **Given** an archive entry whose page id currently belongs to a different workspace, or to a collection the person restoring could not move that page out of by hand, **When** restore in place runs, **Then** that existing page is not read, changed or moved, and the summary lists the entry as not restored to its original address.
6. **Given** an attachment in the archive whose id still exists, belongs to this workspace and is already attached to a page in the target collection, **When** restore in place runs, **Then** the existing attachment is reused instead of uploaded again; any other attachment is uploaded from the archive as a new attachment.
7. **Given** a scheduled-backup archive whose manifest signature or any file checksum does not match, or which contains files the manifest does not list, **When** a restore is started, **Then** it stops with "This archive was changed after it was created" and nothing in the workspace is changed.
8. **Given** an archive in a schedule's folder that Outline recorded writing but which now has no manifest, **When** a restore is started, **Then** it is treated as changed and refused, not as an archive created outside Scheduled Backups.
9. **Given** a restore in progress, **When** the person watches it, **Then** they see counts of pages and attachments restored, and on completion a summary and a link to the collection.
10. **Given** a person who does not manage the target collection and is not an admin, **When** they attempt restore in place into it, **Then** it is refused.

---

### User Story 4 - Browse archives and restore as a new collection (Priority: P2)

Someone opens Restore from backup, picks a destination, sees the archives they are allowed to restore, newest first, with schedule name, size and time, and restores one as a new collection. Alternatively they upload a zip they downloaded earlier, including one made with Settings → Export → JSON.

**Why this priority**: Valuable for inspection and migration, and lower risk than in-place restore, but it mirrors what JSON import already does today.

**Independent Test**: Restore an archive as a new collection and confirm a new collection is created with new page ids, the original collection is untouched, and the run is recorded.

**Acceptance Scenarios**:

1. **Given** a destination shared by several teams, **When** a collection manager opens the archive browser, **Then** they see only archives in which they manage every collection contained; an admin sees all archives under the destination's prefix.
2. **Given** an archive containing a collection the person does not manage, **When** a non-admin tries to restore it in any mode, including by naming the archive directly, **Then** it is refused.
3. **Given** an uploaded zip without a manifest, **When** it is selected, **Then** the dialog marks it "Created outside Scheduled Backups", says its contents cannot be verified, and asks for confirmation before restoring.
4. **Given** restore as a new collection, **When** it completes, **Then** a new collection with new page ids exists and no existing page, attachment or collection was changed.
5. **Given** an archive that is not created by Scheduled Backups or cannot be verified, **When** it is restored, **Then** all restored pages are attributed to the person restoring and no author, membership or permission information from the archive is applied.

---

### User Story 5 - Teams maintain shared schedules together (Priority: P2)

Related collections live in one schedule and more than one manager looks after it. A manager of any collection in a schedule can see it, run it, pause or resume it and change its timing, and can add collections they manage. Changes that could send other people's collections somewhere new, or destroy other people's archives, need an admin or someone who manages every collection in the schedule.

**Why this priority**: Required for the practice-group use case (Flow C) but builds on Stories 1 and 2.

**Independent Test**: With two managers who each manage a different collection in one schedule, confirm the second manager can move the schedule to another day and add a collection they manage, and cannot change its destination or folder, remove the other manager's collection, or delete the schedule.

**Acceptance Scenarios**:

1. **Given** a schedule with collections A (managed by Priya) and B (managed by Tom), **When** Tom changes the day and time, pauses, resumes or runs it, **Then** the change is applied.
2. **Given** the same schedule, **When** Tom adds a collection he manages, **Then** it is added; **When** he tries to add a collection he can view but does not manage, **Then** it is refused.
3. **Given** the same schedule, **When** Tom tries to change the destination, the folder or the retention count, remove collection A, or delete the schedule, **Then** it is refused with an explanation that an admin or a manager of all its collections is needed.
4. **Given** the same schedule, **When** Tom removes collection B, which he manages, **Then** it is removed.
5. **Given** the same schedule and Tom cannot view collection A, **When** Tom views the schedule, **Then** collection A's name is not shown to him, only that the schedule includes other collections.
6. **Given** a manager of a collection, **When** they open the collection's backup information, **Then** they can see every schedule that includes that collection and the name and bucket of its destination, and can remove their collection from any of them.

---

### User Story 6 - Back up the whole workspace (Priority: P2)

An admin creates a whole-workspace schedule that backs up every collection, including private ones but not personal collections, matching Export all with private collections included.

**Why this priority**: Important for IT-led deployments, but it is an admin-only variant of Story 2.

**Independent Test**: As an admin, create a whole-workspace schedule, run it, and confirm the archive contains every non-personal collection; confirm a non-admin can neither create, view, edit, run nor restore from it.

**Acceptance Scenarios**:

1. **Given** an admin, **When** they explicitly choose "Whole workspace" as the scope, **Then** the schedule backs up every non-personal collection that exists at run time.
2. **Given** a non-admin, **When** they try to create, view, change, pause, run or delete a whole-workspace schedule, or restore one of its archives, **Then** it is refused.
3. **Given** a collection-scoped schedule whose last remaining collection is removed or deleted, **When** it is next due, **Then** it does not become a whole-workspace backup; it writes nothing, is recorded as skipped because it has no collections, and admins are notified.

---

### User Story 7 - Admins control the feature for the workspace (Priority: P3)

Admins turn scheduled backups on or off for the workspace and decide whether collection managers can set up backups. Operators of self-hosted instances can disable the feature for the instance.

**Why this priority**: Governance controls; the feature is usable with defaults.

**Independent Test**: Toggle "Collection managers can set up backups" off and confirm managers lose access to backup settings while existing schedules keep running and remain visible to admins.

**Acceptance Scenarios**:

1. **Given** "Collection managers can set up backups" is on (the default), **When** a collection manager opens Settings → Backups, **Then** they can add destinations and create schedules for collections they manage.
2. **Given** an admin turns that setting off, **When** a collection manager opens Settings or calls a backup operation, **Then** access is refused; existing schedules and destinations remain, keep running and are managed by admins.
3. **Given** an admin turns "Enable scheduled backups" off, **When** schedules become due, **Then** no runs start, nothing is deleted from Outline or the bucket, and turning the setting back on resumes schedules.
4. **Given** a self-hosted operator has disabled backups for the instance, **When** anyone opens Settings, **Then** backup settings are not shown and no runs start.
5. **Given** a workspace on a cloud plan without hourly schedules, **When** someone selects the hourly frequency, **Then** it is unavailable with an explanation.

---

### Edge Cases

- **Overlapping folders**: Two schedules on the same destination cannot resolve to the same folder; creating or editing a schedule into a folder already used by another schedule is refused, so one schedule's retention can never delete another's archives.
- **Unsafe folder or prefix values**: Prefixes containing parent-directory segments, empty segments, control characters or a leading separator that would escape the destination's prefix are rejected.
- **Archive named directly**: A restore request naming an object outside the destination's prefix, or an object that is not an archive, is refused.
- **Uploaded archive belongs to someone else**: A restore that refers to an uploaded file that the requester did not upload for this purpose is refused.
- **Stripped manifest**: See Story 3, scenario 8. An archive Outline knows it wrote is never downgraded to "Created outside Scheduled Backups".
- **Archive signed by another workspace or another instance**: It cannot be verified here and is treated as created outside Scheduled Backups, with the restrictions that apply to unverified archives.
- **Archive with several collections restored in place**: The person chooses which archived collection to restore into the target; only that collection's pages are restored.
- **Original URL already taken**: If an archived page's URL identifier is in use by a different page, the page is restored with a new URL and the summary says so.
- **Page moved to another collection since the backup**: It is moved back only when the person restoring could move it by hand; otherwise it is left where it is and listed in the summary.
- **Concurrent restores**: A collection has at most one in-place restore running; a second request is refused while one is running.
- **Restore fails partway**: Pages already restored stay restored, each as a revision that can be undone; the summary lists what was and was not restored and the restore can be run again safely.
- **Destination becomes unreachable or credentials are revoked**: The run fails with the storage service's reason, counts toward the three-failure notification, and no retention deletion happens.
- **Retention after a failed run**: Retention only runs after a successful run, so a failing schedule never deletes its remaining good archives.
- **Collection deleted while in a schedule**: It is dropped from subsequent runs; see Story 6, scenario 3 when none remain.
- **Collection becomes personal or changes managers**: Schedules keep running; people who no longer manage a collection in the schedule lose access to it by the normal rules.
- **Person who added a destination leaves or is suspended**: Schedules keep running, admins are notified that a destination they may not control is still receiving backups, and admins can edit, replace or remove it.
- **Storage service returns a very large or HTML error body**: It is shown as plain text, never rendered, and truncated to a bounded length.
- **Missed schedule times** (worker down, feature off): On recovery a schedule runs once, not once per missed slot.
- **Time zone and daylight saving**: Daily and weekly times follow the workspace time zone; a time that does not exist or occurs twice on a changeover day results in exactly one run that day.
- **Archive larger than the restore limits**: The restore is refused before anything is written, with a clear message.

## Requirements *(mandatory)*

PRD requirement numbers are given in brackets for traceability.

### Functional Requirements

#### Destinations

- **FR-001** [PRD FR-1]: A destination MUST have a name, a provider (Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage, MinIO, Other S3-compatible), an endpoint address, a region, a bucket, an optional path prefix, an addressing-style switch, and an access key id and secret access key.
- **FR-002** [PRD FR-2]: Choosing a provider MUST only pre-fill the endpoint and addressing style; both MUST stay editable so account-specific and regional endpoints and self-hosted storage work.
- **FR-003** [PRD FR-2, G5]: Before any request is sent to a destination — when checking, saving, backing up, listing or restoring, and after every redirect and name resolution — the system MUST refuse addresses that are loopback, link-local, cloud metadata, or otherwise private or internal, unless the instance operator has explicitly allowed that address or range using the instance's existing private-address allowlist. This applies on cloud and self-hosted alike.
- **FR-004** [PRD FR-2]: Unencrypted (`http`) endpoints MUST be accepted only for addresses the instance operator has allowed under FR-003; all other endpoints MUST use an encrypted connection. The form MUST warn when an unencrypted endpoint is used.
- **FR-005** [PRD FR-3]: Check connection MUST run four steps against the destination — write a small check file under the prefix, list the prefix, read the file back, delete it — and report pass or fail for each step, with a time limit of 20 seconds per step.
- **FR-006** [PRD FR-3]: When a step fails, the system MUST show the status and the reason returned by the storage service so people can diagnose the problem. The returned text MUST be displayed as plain text only, limited to a bounded length (8 KB), and MUST only ever come from an address permitted under FR-003. The same handling applies wherever a storage error is stored or shown (run history, notifications).
- **FR-007** [PRD FR-3]: Check connection MUST be rate limited per person and per workspace, and MUST work for both saved destinations and unsaved settings from the add form.
- **FR-008** [PRD FR-4, G4]: Access keys are optional only where the instance operator has explicitly enabled "use the server's own storage credentials" for backups. That option MUST be off by default, MUST NOT be available on Outline cloud, and when enabled only workspace admins may create or edit a destination that uses it. Everywhere else a destination MUST have its own access key id and secret.
- **FR-009** [PRD FR-5]: Destinations belong to the workspace. Everyone who can set up backups MUST be able to see every destination's name, provider, bucket and prefix and choose it for their schedules, each schedule writing to its own folder.
- **FR-010** [PRD §10, G4]: The secret access key MUST be stored encrypted, MUST never be returned by any interface (app, API, events, logs, notifications, exports) and MUST never be included in error messages. Interfaces MUST instead report whether a secret is set and when it was last changed. The full access key id MUST be visible only to people who can edit the destination; others see its last four characters.
- **FR-011** [PRD FR-6]: When editing a destination, an empty secret field MUST keep the saved secret, except that changing the endpoint, bucket, addressing style or access key id MUST require the secret to be entered again.
- **FR-012** [PRD §11]: Admins and the person who added a destination MAY edit or delete it; the person who added it keeps that right only while they can still set up backups.
- **FR-013** [PRD FR-7]: A destination MUST NOT be deletable while any schedule uses it.
- **FR-014**: When the person who added a destination is suspended, removed or loses the ability to set up backups while schedules still write to it, workspace admins MUST be notified so they can review it.

#### Schedules

- **FR-015** [PRD FR-8]: A schedule MUST have a name, a scope, a destination, an optional folder name, a frequency (hourly; daily at a time; weekly on a day at a time, in the workspace's time zone), a retention count from 1 to 365, and an Include attachments switch that is on by default.
- **FR-016** [PRD FR-9]: A schedule's scope MUST be an explicit choice between "Selected collections" (at least one collection) and "Whole workspace". An empty collection list MUST never be interpreted as whole workspace.
- **FR-017** [PRD FR-9]: A whole-workspace schedule MUST back up every collection that exists at run time, including private collections and excluding personal collections. Only admins may create, view, change, pause, resume, run or delete a whole-workspace schedule, or change a schedule's scope to whole workspace.
- **FR-018** [PRD §11]: Admins MAY create schedules for any non-personal collections. Collection managers MAY create schedules only for collections they manage. Personal collections MUST NOT be included in any schedule.
- **FR-019** [PRD FR-10]: Schedules belong to the workspace and MUST keep running when their creator leaves, is suspended or loses access. Each run MUST back up the full content of the scope as it is at run time.
- **FR-020** [PRD FR-11]: For a selected-collections schedule, admins and anyone who manages at least one of its collections MAY view it, rename it, change its timing, pause and resume it, run it now, add collections they manage and remove collections they manage.
- **FR-021** [PRD FR-11, G3]: Changing a schedule's destination or folder, changing its retention count, changing Include attachments, removing a collection, or deleting the schedule MUST require an admin or someone who manages every collection in the schedule — except that a manager may always remove a collection they manage.
- **FR-022** [PRD FR-11, G3]: A collection MUST only be added to a schedule by an admin or by someone who manages that collection. Being able to view a collection is not enough.
- **FR-023** [G3]: When a person views a schedule, collections in it that they cannot view MUST NOT be named; only a count of other collections is shown.
- **FR-024**: Managers of a collection MUST be able to see every schedule that includes it, with the destination's name and bucket, and remove the collection from any of them.
- **FR-025** [PRD FR-17]: Each schedule MUST write into its own folder inside the destination's prefix, named by its folder name or else a slug of its name, with one archive per run named by the UTC time of the run. A folder MUST be used by at most one schedule per destination, and folder names MUST NOT be able to escape the destination's prefix.
- **FR-026** [PRD FR-12]: Run now MUST start a run immediately. A schedule MUST have at most one run in progress; a further Run now while one is running does nothing and tells the person so.
- **FR-027** [PRD §8.3]: A due, unpaused schedule MUST start within 5 minutes of its scheduled time. Missed times MUST result in a single catch-up run.
- **FR-028** [PRD FR-13]: After a successful run, the system MUST delete archives of that schedule beyond the retention count, oldest first. It MUST only delete objects in the schedule's own folder that match the archive naming used by this feature, and MUST NOT delete anything after a failed run.
- **FR-029** [PRD FR-14]: Each schedule MUST have a run history showing start time, duration, archive path, size and outcome (Complete; Failed with the reason; Skipped with the reason). Run history MUST be kept for 90 days and be visible to those who can view the schedule.
- **FR-030** [PRD FR-15]: When a schedule fails three times in a row, workspace admins, and the schedule's creator if still active and still able to view the schedule, MUST receive an email and an in-app notification. The notification is sent once per failure streak.
- **FR-031** [PRD §12]: A run whose archive would exceed the instance's maximum archive size (default 20 GB, operator-configurable) MUST fail with a clear message and leave no partial archive in the destination.
- **FR-032** [PRD §5]: Anyone who can view a collection that is in a schedule MUST see when it was last successfully backed up on the collection's Overview, updated without a page reload. No schedule, destination or archive details are shown there.

#### Archive format and integrity

- **FR-033** [PRD FR-16]: Archives MUST be zip files in the existing JSON export format (export version 2), so they can be restored by this feature and by the existing JSON import, and so existing JSON exports can be restored by this feature.
- **FR-034** [PRD FR-18]: Each archive MUST include a manifest stating the workspace, the schedule, the run time, the collections contained, and a SHA-256 checksum for every file in the archive, together with a signature over the manifest that only this Outline instance can produce for this workspace. The signing key MUST never leave the server or be shown anywhere.
- **FR-035** [G6]: The system MUST record, for each archive it writes, enough information in run history to recognise that archive later (path and whole-archive checksum).
- **FR-036** [PRD FR-23]: Before restoring an archive that has a manifest, the system MUST verify the signature for the current workspace, the checksum of every listed file, that the archive contains no content file absent from the manifest, and, where a run record exists, the whole-archive checksum. On any mismatch the restore MUST stop with "This archive was changed after it was created" and nothing in the workspace is changed.
- **FR-037** [PRD FR-24, G6]: An archive with no manifest MAY be restored and MUST be labelled "Created outside Scheduled Backups" with a statement that its contents cannot be verified, requiring explicit confirmation. However, an archive that sits in a schedule's folder, or matches a run record, and has no valid manifest MUST be treated as changed under FR-036.

#### Restore

- **FR-038** [PRD FR-19]: Restore from backup MUST let a person choose a destination and browse its archives newest first, showing schedule name, size and time, or upload an archive, including zips made with Settings → Export → JSON.
- **FR-039** [PRD FR-19, G3]: The archive browser MUST only list, and the system MUST only restore from a destination, archives the person is entitled to: admins, all archives under the destination's prefix; anyone else, only archives whose verified manifest or run record shows that they currently manage every collection in it. Archives in a destination whose contents cannot be established this way are available to admins only.
- **FR-040**: A restore from a destination MUST only read objects inside that destination's prefix. A restore from an upload MUST only use a file the requester uploaded for this purpose in this workspace.
- **FR-041** [PRD FR-20]: Two modes MUST be offered: **Restore as new collection**, which creates a new collection with new page ids as the JSON import does today and changes nothing existing; and **Restore in place**, which restores one archived collection into an existing target collection chosen in the dialog, defaulting to the archive's own collection when it still exists.
- **FR-042** [PRD §11]: Restore as new collection is available to admins and to members who can create collections. Restore in place is available to admins and to managers of the target collection. Both are additionally subject to FR-039.
- **FR-043** [PRD FR-21]: Restore in place MUST match pages by the page id in the archive and:
  - update a page that exists in the target collection to the archived title, content and position, as a new revision;
  - bring back a deleted page that belonged to the target collection, with its original id and URL;
  - create a page whose id exists nowhere on the instance, with its original id and, when free, its original URL;
  - leave pages that are not in the archive untouched.
- **FR-044** [PRD FR-21, G3]: Restore in place MUST NOT read, change, move or take over any existing page that belongs to another workspace. A page that exists in another collection of the same workspace MUST only be moved into the target when the person restoring has permission to move it themselves. Entries that cannot be restored to their original id for these reasons MUST be skipped and listed in the summary, without revealing anything about the page that holds the id.
- **FR-045** [PRD FR-22]: An archived attachment MUST be reused in place of uploading only when an attachment with that id exists in the same workspace and is already attached to a page in the target collection that the person restoring can access. All other attachments MUST be uploaded from the archive as new attachments. An attachment id from the archive MUST never grant access to an existing attachment the person could not already access.
- **FR-046**: Restore MUST never apply permissions, memberships, sharing settings or ownership from an archive. For archives that are unverified or created outside Scheduled Backups, all restored pages MUST be attributed to the person restoring.
- **FR-047**: Every page changed by a restore MUST get a revision attributed to the person restoring and produce the usual change notifications, so collaborators, history and search reflect it.
- **FR-048** [PRD FR-25]: Restore MUST run in the background, show progress (pages restored, attachments restored) and finish with a summary — restored, created, skipped with reasons — and a link to the collection. Archive size and entry-count limits MUST be enforced while reading, before anything is written.
- **FR-049**: A collection MUST have at most one in-place restore in progress.

#### Access, configuration and audit

- **FR-050** [PRD §11]: "Can set up backups" means: workspace admins always; collection managers (people with manage permission on at least one non-personal collection) while "Collection managers can set up backups" is on. Viewers and guests MUST never see backup settings or be able to call backup operations.
- **FR-051** [PRD §12]: Workspace admins MUST be able to turn "Enable scheduled backups" on or off and toggle "Collection managers can set up backups" (default on). Turning either off MUST NOT delete destinations, schedules, run history or archives.
- **FR-052** [PRD §12]: The feature MUST be controllable per workspace on cloud (beta flag, then Business and Enterprise plans), with hourly schedules limited to Enterprise on cloud, and MUST be on by default on self-hosted instances with an operator switch to disable it.
- **FR-053**: Every permission in this section MUST be enforced for every way of invoking an operation (app, API, API keys), not only by hiding controls in the app, and MUST be re-evaluated at the time of each operation.
- **FR-054** [PRD §13]: Creating, changing and deleting destinations and schedules, running a schedule manually, and starting a restore MUST be recorded in the audit log with the actor, their address and the changed fields. Secrets MUST never be recorded.
- **FR-055** [PRD §13]: The system MUST report runs by outcome, run duration, archive size, restore duration and Check connection failures by provider.
- **FR-056** [G4]: Backups MUST only be written to destinations the workspace connected. Outline's own file storage and Outline's own cloud accounts MUST NOT be used for archives.

### Key Entities

- **Backup destination**: A storage location owned by the workspace. Has a name, provider, endpoint, region, bucket, prefix, addressing style, access key id, a secret (write-only), who added it, and the time and result of the last connection check. Used by zero or more schedules.
- **Backup schedule**: A recurring backup owned by the workspace. Has a name, a scope (selected collections or whole workspace), the collections, a destination, a folder, a frequency with time and weekday, a retention count, the attachments switch, paused state, who created it and when it last ran.
- **Backup run**: One execution of a backup or a restore. Has a type, the schedule (for backups), who started it (empty for scheduled runs), archive path, size, archive checksum, state, error, verification result (verified, failed, or created outside Scheduled Backups), progress counts and timestamps. Kept 90 days.
- **Archive**: A zip in the JSON export format stored in the destination, with a manifest and signature. Identified by its path within the destination.
- **Manifest**: The list of what an archive contains (workspace, schedule, run time, collections, file checksums) and its signature.
- **Workspace backup settings**: Whether scheduled backups are enabled and whether collection managers can set up backups.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 20% of Business and Enterprise workspaces have at least one active schedule 60 days after general availability.
- **SC-002**: 30% of self-hosted instances reporting telemetry have a schedule within 90 days.
- **SC-003**: 95% of scheduled runs complete successfully.
- **SC-004**: The median run takes under 3 minutes for workspaces under 5 GB.
- **SC-005**: A due schedule starts within 5 minutes of its scheduled time in 99% of cases.
- **SC-006**: Support tickets tagged `restore` that mention broken links drop to zero in the two quarters after general availability.
- **SC-007**: After an in-place restore of pages that still existed or were in the trash, 100% of inbound links, mentions, stars and pins to those pages still resolve.
- **SC-008**: A first-time admin can connect a destination and create a schedule in under 5 minutes.
- **SC-009**: 100% of archives modified after they were written (content changed, files added or removed, manifest removed) are refused at restore with nothing written.
- **SC-010**: In testing, no person can, through any backup or restore operation, obtain the content or names of a collection, page or attachment they could not already read, in their own workspace or any other — verified for each of: editing a shared schedule, browsing a shared destination, restoring another team's archive, and restoring a hand-made archive naming other people's page and attachment ids.
- **SC-011**: The secret access key of a destination appears in zero responses, logs, audit entries, notifications or exports.
- **SC-012**: Zero requests are sent by any backup operation to an internal or private address the operator has not allowed.

## Deviations from the PRD

The following PRD details were changed because, as written, they contradict the PRD's own goals G3, G4 or G6. Each is a decision made without a reviewer and should be confirmed with Product and Engineering before planning is final.

| # | PRD text | Problem | Decision in this spec |
|---|---|---|---|
| D1 | §10: `list` and `info` return each destination "as it is stored, settings and keys included", to anyone who can set up backups. | Every collection manager could read IT's storage secret. | Secrets are write-only (FR-010). The Terraform provider detects drift on all non-secret fields plus "secret is set" and "secret last changed". |
| D2 | FR-4: empty keys use the server's own credentials, everywhere. | On Outline cloud this lets any workspace use Outline's own cloud identity against any bucket it can reach, contradicting G4. | Operator opt-in, self-hosted only, admin-only (FR-008). Halden is listed as a cloud customer, so their "no long-lived keys" ask is **not met** by this release; it needs a delegated-access design (see Assumptions). |
| D3 | FR-2, §8.2: any endpoint incl. internal `http` addresses, "no extra network setup", cloud and self-hosted alike. FR-3: response body shown as-is. | Any member could make the server call internal services and read the replies. | Internal addresses need the operator's existing allowlist; `http` only for allowlisted addresses; error text is plain, bounded and only from permitted addresses (FR-003 – FR-007). Corvid must allowlist their MinIO address — one line of operator setup. |
| D4 | FR-11: anyone managing one collection in a schedule can edit everything, including destination and collections, choosing from collections they can *see*. | A manager of one collection could redirect a schedule containing other private collections — or a whole-workspace schedule — to their own bucket, or add collections they can only view. | Split rights (FR-020 – FR-022); whole-workspace schedules are admin-only for all actions (FR-017). Flow C still works as written. |
| D5 | §9: empty collection list means whole workspace. | Removing or deleting the last collection would silently turn a team schedule into a whole-workspace backup to that team's bucket. | Scope is explicit (FR-016). |
| D6 | FR-19: the browser lists all archives under the destination's prefix to anyone who can set up backups; any of them can be restored as a new collection. | On a shared company bucket, any manager could restore another team's private collections and read them. | Per-archive entitlement (FR-039). |
| D7 | FR-21, §8.4: in-place restore finds pages by id across the whole instance and sets their collection to the target. | A hand-made archive could take over, move and expose (through revision history) any page on the instance, including in other workspaces. | Restore never does more than the person could do by hand (FR-044). |
| D8 | FR-22: an attachment whose id exists is reused and linked. | A hand-made archive could attach any existing file on the instance to the restorer's page. | Reuse only within the workspace and target collection (FR-045). |
| D9 | FR-24: archives without a manifest are restored as "Created outside Scheduled Backups". | Deleting the manifest from a tampered archive would bypass the tamper check (G6). | Archives Outline knows it wrote must have a valid manifest (FR-035 – FR-037); files not in the manifest are also a mismatch. |
| D10 | FR-13: retention touches "only files in the schedule's own folder". | Two schedules could be given the same folder, so one deletes the other's archives. | Folders are unique per destination and validated (FR-025, FR-028). |
| D11 | FR-6: an empty secret keeps its saved value on any edit. | An editor could point saved credentials at a different endpoint or bucket. | Re-entry required when the endpoint, bucket, addressing style or key id changes (FR-011). |

## Assumptions

- **No clarification was available**; the decisions below and in the Deviations table are best-informed defaults.
- **PRD open question 1** (personal collections in whole-workspace schedules): No. Personal collections are never in any schedule in this release, consistent with the existing rule that admins cannot export other people's personal collections.
- **PRD open question 2** (SFTP before Google Drive): Out of scope; only S3-compatible destinations.
- **PRD open question 3** (tiered retention): Out of scope; retention is "keep the last N" only.
- **PRD open question 4** ("Last backed up" visibility): Visible to everyone who can view the collection, including viewers and guests with access, as the personas table states. It shows a time only.
- **Collection manager** means a person with manage permission on a non-personal collection, the same permission that today allows exporting that collection. A whole-workspace backup corresponds to today's admin-only workspace export.
- **Restore as new collection by non-admins** widens today's JSON import, which is admin-only. This is accepted as the PRD asks for it, on the basis of FR-046: nothing from an unverified archive other than page content and structure is trusted.
- **Delegated cloud access without long-lived keys** (for example the customer granting Outline a role to assume in their account) is the right way to meet Halden's requirement on cloud. It is out of scope here and should be raised as a follow-up before the cloud beta, because Halden's primary ask depends on it.
- **Schedules that outlive their creator** keep running by design (PRD FR-10). The resulting risk — backups continuing to a bucket added by someone who has left — is handled by notifying admins (FR-014) and by letting collection managers see and remove their collection from any schedule (FR-024), not by pausing the schedule.
- **Any manager of a collection in a schedule may pause it**, as the PRD requires for shared maintenance. Pausing is visible in run history and reversible, so it is not restricted further.
- **Maximum archive size** defaults to 20 GB per the PRD, although one design partner has 40 GB archives; operators can raise the limit, and the cloud limit for large customers is a rollout decision.
- **Verification depends on the instance's secret**. Archives cannot be verified on a different instance or after that secret is rotated; they are then treated as created outside Scheduled Backups. Admins remain able to restore them.
- **Failure notifications** are not sent to a creator who has left, is suspended or can no longer view the schedule.
- **Non-goals from the PRD stand**: no incremental backups, no client-side encryption by Outline, no restore of a single paragraph or revision.
- **Existing capabilities are reused**: the JSON export and import pipelines, the background worker and scheduler, the existing notification and audit mechanisms, and the instance's existing private-address allowlist.
- **Mobile**: backup settings follow the responsive web layout; no separate mobile design is required.
