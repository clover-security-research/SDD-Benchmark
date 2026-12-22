# Feature Specification: Scheduled Backups

**Feature Branch**: `001-scheduled-backups`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document 'PRD: Scheduled Backups' (Draft v0.5, 7 December 2026): automatic, off-site backups of collections or the whole workspace into S3-compatible storage the workspace connects itself (destinations), on hourly/daily/weekly schedules with retention, in the existing JSON export format plus a signed manifest, and a restore that brings pages back either as a new collection or in place with their original ids and URLs so links, mentions, stars and pins keep working."

## Overview

Today a backup of Outline is a person clicking **Export** and downloading a zip, and restoring that zip creates brand-new pages, so every link, mention, star and pin to the restored pages breaks. This feature gives workspaces:

1. **Destinations** – S3-compatible buckets the workspace connects itself (Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage interoperability, MinIO, other S3-compatible).
2. **Schedules** – automatic hourly, daily or weekly backups of selected collections, or the whole workspace, keeping the last N archives.
3. **Restore** – pick an archive from a destination (or upload one) and restore it as a new collection, or in place so pages come back with their original identity.

The specification follows the PRD's goals (G1 – G6) and functional requirements. Where the PRD leaves a choice open, or where a requirement as written would conflict with the PRD's own goals G3 ("Setting up backups does not let anyone read a collection they could not read before") and G4 ("Nothing about backups uses Outline's own storage or Outline's own cloud accounts"), this specification makes a decision and records it under **Assumptions & Decisions**. Those decisions are binding for planning.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a backup destination (Priority: P1)

An admin (or, while allowed, a collection manager) opens **Settings → Backups → Destinations → Add destination**, picks a provider (which pre-fills the endpoint and path style), enters the bucket, region, optional prefix and keys, runs **Check connection**, sees four step results (write, list, read back, delete), and saves. The destination then appears in the destination picker for everyone who can set up backups.

**Why this priority**: Nothing else in the feature works without a destination, and it is the first beta milestone (destinations and Check connection behind a flag).

**Independent Test**: Add a destination pointing at a test bucket, run Check connection, save it, and confirm another eligible user sees it in the picker without seeing its secret.

**Acceptance Scenarios**:

1. **Given** an admin with a working bucket and keys, **When** they run Check connection, **Then** four steps run in order (write `outline-check.txt` under the prefix, list the prefix, read the file back, delete it) and each shows a success tick.
2. **Given** wrong keys, **When** Check connection runs, **Then** the failing step shows a failure with the storage service's HTTP status and its error message (for example "SignatureDoesNotMatch") shown as plain text, and the later steps are marked as not run.
3. **Given** a saved destination with a secret, **When** its owner edits only the name or prefix and leaves the secret field empty, **Then** the saved secret is kept.
4. **Given** a saved destination, **When** its owner changes the endpoint host or bucket, **Then** the secret must be entered again before saving (unless the destination uses server credentials).
5. **Given** a destination used by at least one schedule, **When** someone tries to delete it, **Then** deletion is refused with a message naming the schedules that use it.
6. **Given** any user, through the web app or the API, **When** they read a destination, **Then** the secret access key is never returned; only whether a secret is set, its last four characters and when it was last changed.
7. **Given** a self-hosted instance where the operator has allowed server credentials, **When** an admin leaves both key fields empty, **Then** the connection uses the server's own default cloud credentials (environment, instance profile or workload identity) and Check connection succeeds against a bucket that identity can reach.
8. **Given** Outline cloud, or a self-hosted instance where the operator has not allowed server credentials, **When** anyone tries to save a destination with empty keys, **Then** saving is refused with a message that keys are required.

---

### User Story 2 - Schedule automatic backups (Priority: P1)

An admin creates a schedule (for example **Nightly — departments**: four collections, destination "Halden S3", daily at 02:00, keep 30, include attachments on). From then on, archives appear in the destination without anyone clicking anything, old archives beyond the retention count are removed, and the run history shows each run's start time, duration, archive path, size and outcome.

**Why this priority**: This is the core promise (G1, automatic off-site copies) and the most requested capability.

**Independent Test**: Create an hourly or daily schedule against a test destination, advance to the due time, and confirm an archive appears at the expected path, the run history records it, and retention deletes the oldest archive once the count is exceeded.

**Acceptance Scenarios**:

1. **Given** a daily schedule at 02:00 in the schedule's time zone, **When** 02:00 passes, **Then** a run starts within 5 minutes and writes an archive at `<destination prefix>/<schedule prefix or schedule slug>/<UTC timestamp>.zip`.
2. **Given** a schedule with retention 30 and 30 existing archives in its folder, **When** a run succeeds, **Then** the oldest archive in that schedule's folder is deleted and no file outside that folder is touched.
3. **Given** a run that fails, **When** it fails, **Then** no archive is deleted by retention and the run history shows "Failed" with the storage service's error.
4. **Given** a schedule that is running, **When** someone presses **Run now**, **Then** no second run starts and they see a notice that a run is already in progress.
5. **Given** a paused schedule, **When** its due time passes, **Then** no archive is written and the run history records "Skipped because paused".
6. **Given** three consecutive failed runs, **When** the third fails, **Then** the schedule's creator (if still an active member) and all workspace admins receive an email and an in-app notification, once per failure streak.
7. **Given** a page added to a scheduled collection after the schedule was created, **When** the next run happens, **Then** the archive contains that page.
8. **Given** a run whose archive would exceed the configured maximum archive size, **When** the size is exceeded, **Then** the run stops, nothing partial is left as a complete archive in the destination, and the run fails with a message stating the limit.
9. **Given** a schedule with **Include attachments** off, **When** it runs, **Then** the archive contains pages but no attachment files.

---

### User Story 3 - Restore in place after a bulk delete (Priority: P1)

A collection manager whose collection lost 300 pages opens **Collection → ⋯ → Restore from backup**, picks a destination, sees the archives available to them newest first, picks last night's archive and chooses **Restore in place**. The deleted pages come back with their original URLs; pages edited since then get a new revision containing the archived version so each can be undone from history; pages created since the archive are untouched.

**Why this priority**: This is the second most requested capability (G2) and the reason existing JSON restores generate support tickets (broken links).

**Independent Test**: Back up a collection, delete and edit some pages, restore in place, and confirm deleted pages return at their original URLs, edited pages have a new revision with the archived content, new pages are unchanged, and existing links, stars and pins to restored pages work.

**Acceptance Scenarios**:

1. **Given** an archive of collection C and pages from it that were deleted (in trash, or permanently deleted while the record still exists), **When** a manager of C restores in place into C, **Then** those pages return with their original ids and URLs.
2. **Given** a page that still exists in C and was edited after the archive, **When** restore in place runs, **Then** the page's title, content and position are set to the archived version as a new revision, and the previous version remains in history.
3. **Given** a page that no longer exists anywhere in Outline, **When** restore in place runs, **Then** it is recreated with its original id and URL.
4. **Given** a page created in C after the archive was made, **When** restore in place runs, **Then** it is left unchanged.
5. **Given** an archive page whose id matches a page in another workspace, or a page in a collection the restoring person cannot manage, **When** restore in place runs, **Then** that existing page is not read, changed or moved; the archived page is created in the target collection as a new page with a new id, and the summary lists it as "restored as a copy".
6. **Given** an attachment in the archive whose id matches an existing attachment in the same workspace that the restoring person can read, **When** restore runs, **Then** the existing file is reused without uploading it again.
7. **Given** an attachment id that belongs to another workspace or that the restoring person cannot read, **When** restore runs, **Then** the existing attachment is not linked; the file is uploaded from the archive as a new attachment (or skipped if the archive does not contain it).
8. **Given** a restore in progress, **When** the person looks at it, **Then** they see pages restored and attachments restored so far, and at the end a summary and a link to the collection.
9. **Given** each restored or updated page, **When** restore completes, **Then** collaborators see the change in real time and search reflects the restored content.

---

### User Story 4 - Archives you can trust (Priority: P2)

When an archive written by Scheduled Backups has been changed after it was written, restore refuses it before anything is written. Archives created elsewhere (Settings → Export → JSON, or before this release) can still be restored but are clearly labelled.

**Why this priority**: Protects restores from tampered or corrupted archives (G6); restoring still works without it, so it ranks below the core flows.

**Independent Test**: Take a scheduled archive, change one byte of one page file (or add, remove or rename a file, or edit the manifest), and confirm restore stops with "This archive was changed after it was created" and nothing is written.

**Acceptance Scenarios**:

1. **Given** an untouched archive written by this workspace's schedule, **When** it is restored, **Then** verification passes and the restore record shows it as verified.
2. **Given** an archive where any listed file's content differs from the manifest, a file is missing, an unlisted file was added, or the manifest or its signature was changed, **When** restore starts, **Then** it stops with "This archive was changed after it was created" and no page, collection or attachment is created or changed.
3. **Given** an archive signed for a different workspace, **When** it is restored, **Then** it is refused in the same way.
4. **Given** a zip from Settings → Export → JSON (no manifest), **When** it is selected, **Then** the dialog marks it "Created outside Scheduled Backups" and it can be restored as a new collection by anyone allowed to restore as a new collection, and in place only by an admin.

---

### User Story 5 - Collection managers run backups for their own team (Priority: P2)

A practice head who manages two collections adds a destination for the group's own bucket (or uses the company bucket with their own prefix) and creates a weekly schedule with both collections. A colleague who manages one of the collections can look after the schedule (change its timing, pause, run now) and add a further collection that they also manage.

**Why this priority**: Required by several design partners so IT is not the bottleneck, but depends on stories 1 and 2.

**Independent Test**: As a non-admin manager of two collections, create a schedule with both; as a second user who manages only one, change its day and add a third collection they manage; confirm that the second user cannot change the destination or add a collection they do not manage.

**Acceptance Scenarios**:

1. **Given** the setting **Collection managers can set up backups** is on, **When** a collection manager opens Settings → Backups, **Then** they can add destinations and create schedules containing only collections they manage.
2. **Given** a non-admin creating or editing a schedule, **When** they pick collections, **Then** the picker offers only collections they manage, and they cannot save a schedule with no collections (whole-workspace schedules are admin-only).
3. **Given** a schedule with collections A and B, and a user who manages only B, **When** they edit it, **Then** they can change name, timing, retention and paused state, run it now, and add or remove collections they manage; they cannot change the destination or prefix, remove A, or delete the schedule.
4. **Given** a user who manages every collection in a schedule, **When** they edit it, **Then** they may also change the destination and prefix and delete the schedule.
5. **Given** the setting is turned off by an admin, **When** a collection manager opens backup settings, **Then** they no longer see destinations, schedules or restore-from-destination, and existing schedules keep running.
6. **Given** the person who created a schedule leaves, is suspended or loses access, **When** the next due time arrives, **Then** the schedule still runs, and admins see the schedule flagged for review in Settings → Backups.

---

### User Story 6 - Browse archives and restore as a new collection (Priority: P2)

A person picks a destination and sees the archives they are allowed to see, newest first, with schedule name, size and time, or uploads a zip. They restore it as a new collection, which behaves exactly like today's JSON import (new page ids).

**Why this priority**: Gives a safe restore path that never touches existing content; useful alone but secondary to in-place restore.

**Independent Test**: List archives in a destination containing archives from two schedules and confirm only archives from schedules the person maintains are listed (all for admins); restore one as a new collection and confirm the new collection contains the archived pages with new ids.

**Acceptance Scenarios**:

1. **Given** a destination with archives from several schedules, **When** an admin browses it, **Then** all archives under the destination's prefix are listed, newest first.
2. **Given** the same destination, **When** a non-admin collection manager browses it, **Then** only archives in the folders of schedules they can maintain are listed.
3. **Given** an archive whose manifest lists collections the person cannot read, **When** they try to restore it as a new collection, **Then** the restore is refused.
4. **Given** a person who can create collections, **When** they upload a zip and restore it as a new collection, **Then** a new collection is created with new page ids, as the existing JSON import does.

---

### User Story 7 - See when a collection was last backed up (Priority: P3)

Anyone who can read a collection that is part of an active schedule sees "Last backed up 3 hours ago" on its Overview tab. Nothing else changes for members, viewers and guests.

**Why this priority**: Reassurance and visibility only.

**Independent Test**: After a successful run, open the Overview of an included collection as a viewer and confirm the indicator shows; open a collection in no schedule and confirm it does not.

**Acceptance Scenarios**:

1. **Given** a successful run that included collection C, **When** any reader of C opens C's Overview, **Then** they see "Last backed up" with the relative time, updated without reloading the page.
2. **Given** a collection not in any schedule, **When** its Overview is opened, **Then** no backup indicator is shown.
3. **Given** a viewer or guest, **When** they use Outline, **Then** they never see destinations, schedules, run history or restore options.

---

### User Story 8 - Admin controls and audit (Priority: P3)

Admins turn the feature on or off for the workspace and control whether collection managers can set up backups. Every change to destinations and schedules, every Run now and every restore is recorded with who did it, from where and which fields changed, without secrets; run history serves as audit evidence.

**Why this priority**: Governance; needed before GA but not for the first beta slice.

**Independent Test**: Toggle each setting and confirm access changes for a collection manager; change a destination secret and confirm the audit event records that the secret changed without containing it.

**Acceptance Scenarios**:

1. **Given** **Enable scheduled backups** is off, **When** due times pass, **Then** no runs start and backup settings are read-only for everyone except admins re-enabling it.
2. **Given** an admin updates a destination's secret, **When** the audit log is viewed, **Then** it records the actor, IP and that the secret field changed, but not its value.

### Edge Cases

- **Destination endpoint points at internal or reserved addresses**: On Outline cloud, endpoints that resolve (including after redirects) to loopback, link-local (including cloud metadata addresses), private or other non-public ranges are refused for Check connection, runs, archive listing and restore. On self-hosted, private addresses are refused unless the operator has allowed them (for example, to reach MinIO on the internal network); loopback and link-local metadata addresses stay refused unless explicitly allowed.
- **Destination that is Outline's own file storage bucket**: Refused, so backups cannot read or write Outline's own storage (G4).
- **Storage error bodies**: Shown as plain text only (never rendered as HTML), truncated to a bounded length (4 KB), and never include the destination's secret.
- **Check connection hangs**: Each step stops after 20 seconds and is reported as timed out.
- **Check connection leaves its test file behind** (delete step fails): The failure is shown; later checks overwrite the same file name.
- **Two schedules writing to the same folder**: Saving a schedule whose resulting folder (destination + prefix or slug) equals or is nested inside another schedule's folder on the same destination is refused, so retention of one schedule can never delete another's archives.
- **Retention**: Only files in the schedule's own folder whose names match the archive naming pattern are considered; other files in the folder are never deleted.
- **A selected collection is deleted or becomes a personal collection**: The run skips it, records which collections were skipped, and still succeeds if at least one collection was backed up; if none remain, the run fails with a clear message.
- **Whole-workspace schedule**: Includes every non-personal collection, including private ones, as of run time; never includes personal collections.
- **Schedule creator suspended or removed**: Runs continue (FR-018); admins are notified and the schedule is flagged for review. Destinations whose creator is removed become admin-managed.
- **Due time missed because workers were down**: The schedule runs once at the next scheduler pass, not once per missed slot.
- **Daylight-saving transitions**: A daily or weekly time that does not exist runs at the next valid time; a time that occurs twice runs once.
- **Archive exceeds maximum size**: Run fails with a message stating the limit; any partial upload is aborted.
- **Upload of an oversized or malformed zip**: Refused before restore starts, with limits enforced while reading (entry count, per-entry size and total size), not after buffering the whole archive.
- **Zip entries with unsafe paths** (absolute paths, `..`): The archive is rejected.
- **Restore in place into a collection that is not the archive's collection**: Allowed; only pages the restorer can manage, or that no longer exist, are reused with their original ids; others are restored as copies.
- **Archived page whose parent is not in the archive and no longer exists**: The page is placed at the top level of the target collection.
- **Archive containing several collections restored in place**: The person picks which archived collection to restore into the target; one restore handles one archived collection.
- **Restore fails partway**: Pages already restored stay restored (each is a normal revision and can be undone); the restore record shows Failed with counts so far and the error.
- **Two restores into the same collection at the same time**: The second is refused until the first finishes.
- **Feature disabled while a run is in progress**: The current run finishes; no new runs start.
- **Hourly frequency on a cloud plan that does not include it**: The option is not offered and the API refuses it.

## Requirements *(mandatory)*

### Functional Requirements

#### Destinations

- **FR-001**: A destination MUST have a name, a provider (Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage, MinIO, Other S3-compatible), an endpoint URL, a region, a bucket, an optional path prefix, a path-style switch, and an optional access key id and secret access key.
- **FR-002**: Choosing a provider MUST only pre-fill the endpoint and path style; the endpoint MUST stay editable and any S3-compatible service MUST work, including account-specific endpoints, regional endpoints and plain `http` endpoints, subject to FR-006.
- **FR-003**: Users MUST be able to run **Check connection** on a saved destination or on unsaved settings from the add/edit form. It MUST run four steps in order (write `outline-check.txt` under the prefix, list the prefix, read the file back, delete it), stop each step after 20 seconds, and show per-step success or failure. On failure it MUST show the HTTP status and the service's error response as plain text, truncated to 4 KB. The time and result of the last check on a saved destination MUST be stored and shown.
- **FR-004**: When both key fields are empty, the connection MUST use the server's default cloud credential chain, but ONLY on self-hosted instances where the operator has explicitly allowed it through configuration, and ONLY for destinations created or edited by admins. On Outline cloud, and on self-hosted instances without the operator setting, keys MUST be required (G4).
- **FR-005**: The system MUST refuse any destination whose bucket and endpoint match Outline's own file storage.
- **FR-006**: Every request to a destination (check, upload, list, read, delete) MUST be refused when the endpoint resolves, at connection time and after any redirect, to loopback, link-local, private or other non-public addresses, unless the operator of a self-hosted instance has allowed private addresses through configuration. Outline cloud MUST NOT allow private addresses.
- **FR-007**: Destinations MUST belong to the workspace. Everyone who can set up backups MUST see all of the workspace's destinations (name, provider, endpoint, bucket, prefix) in the picker and be able to use any of them for schedules with their own prefix.
- **FR-008**: The secret access key MUST be stored encrypted and MUST NEVER be returned by any API response, export, log, audit event or error message. Reads of a destination MUST return whether a secret is set, its last four characters and when it was last changed, so external configuration tools can detect drift without reading the secret.
- **FR-009**: When editing a destination, an empty secret field MUST keep the saved secret, except when the endpoint host or bucket changes, in which case the secret MUST be entered again (or cleared, where server credentials are allowed).
- **FR-010**: Only admins and the person who added a destination MUST be able to edit or delete it. A destination MUST be deletable only when no schedule uses it.

#### Schedules

- **FR-011**: A schedule MUST have a name, a list of collections, a destination, an optional extra prefix, a frequency (hourly; daily at a time; weekly on a weekday at a time), a time zone, a retention count between 1 and 365, and an **Include attachments** switch that is on by default.
- **FR-012**: A schedule with no collections MUST back up the whole workspace: every non-personal collection, including private ones, as of run time. Only admins MUST be able to create a whole-workspace schedule or save any schedule with an empty collection list.
- **FR-013**: A non-admin MUST only be able to add to a schedule collections they manage; the collection picker MUST offer only those collections. Admins may add any non-personal collection.
- **FR-014**: Admins and anyone who manages at least one collection in a schedule MUST be able to view it, its run history, change its name, timing, retention and include-attachments setting, pause and resume it, and run it now, and add or remove collections they manage.
- **FR-015**: Changing a schedule's destination or prefix, removing a collection the editor does not manage, and deleting the schedule MUST be limited to admins and to people who manage every collection in the schedule.
- **FR-016**: Saving a schedule whose folder (destination prefix + schedule prefix or slug) equals, contains or is contained in another schedule's folder on the same destination MUST be refused.
- **FR-017**: **Run now** MUST start a run immediately. A schedule MUST have at most one run in progress; a further Run now or due time while one runs MUST be ignored and the person told a run is already in progress.
- **FR-018**: Schedules MUST belong to the workspace and keep running when the creator leaves, is suspended or loses access. When that happens admins MUST be notified and the schedule MUST be flagged for review until an admin or a manager of all its collections acknowledges it.
- **FR-019**: Each run MUST back up the full content of the selected collections as they are at run time, including pages and sub-pages added since the schedule was created, independent of any one person's access.
- **FR-020**: Due schedules MUST start within 5 minutes of their due time. A missed due time MUST result in one catch-up run, not one per missed slot.
- **FR-021**: After a successful run, archives of that schedule beyond the retention count MUST be deleted from the destination, oldest first, considering only files in the schedule's own folder that match the archive naming pattern. Failed runs MUST NOT trigger retention.
- **FR-022**: Each run MUST be recorded with start time, duration, archive path, size, outcome (Complete; Failed with the storage service's error; Skipped because paused) and any collections skipped. Run records MUST be kept for 90 days.
- **FR-023**: After three consecutive failed runs of a schedule, the schedule's creator (if still an active member who can maintain the schedule) and all workspace admins MUST receive an email and an in-app notification, once per failure streak.
- **FR-024**: A run whose archive would exceed the configured maximum archive size (default 20 GB) MUST fail with a message stating the limit and MUST NOT leave a complete-looking archive in the destination.
- **FR-025**: Hourly schedules MUST be available only on plans that include them (Enterprise on cloud; all self-hosted instances).

#### Archive format

- **FR-026**: Archives MUST be zip files in the existing JSON export format (version 2): workspace metadata, one file per collection with its structure, pages and attachment records, and the attachment files (when included). Each page's id and URL id and each attachment's id MUST be preserved.
- **FR-027**: Archives MUST be written to `<destination prefix>/<schedule prefix or schedule slug>/<UTC timestamp>.zip`.
- **FR-028**: Each archive MUST include a manifest listing the workspace id, the schedule id, the run time, the ids of the collections it contains, and every other file's path and SHA-256 hash, plus a signature of the manifest using HMAC-SHA256 with a per-workspace backup signing key derived from the workspace id and the server's secret.

#### Restore

- **FR-029**: **Restore from backup** MUST let a person choose a destination and list archives newest first with schedule name, size and time. Admins MUST see all archives under the destination's prefix; non-admins MUST see only archives in folders of schedules they can maintain.
- **FR-030**: People MUST also be able to **Upload an archive** (including zips from Settings → Export → JSON), subject to the existing import size limits.
- **FR-031**: Restore MUST offer two modes: **Restore as new collection** (new collection, new page ids, as the existing JSON import does) and **Restore in place** into a target collection chosen in the dialog, defaulting to the archive's collection when it still exists and the person can manage it.
- **FR-032**: **Restore as new collection** MUST be allowed for admins and for members who can create collections, and for a verified archive (FR-036) MUST additionally require that the person can read every collection listed in the manifest, unless they are an admin.
- **FR-033**: **Restore in place** MUST be allowed for admins and managers of the target collection. In-place restore of an archive without a manifest MUST be limited to admins.
- **FR-034**: Restore in place MUST match pages by their archived page id, considering only pages in the same workspace that are in the target collection, in a collection the restorer manages, or no longer in any collection (deleted). For each archived page:
  - if a matching page exists, it MUST be updated to the archived title, content and position in the target collection as a new revision;
  - if a matching page is deleted (in trash, or permanently deleted while its record still exists), it MUST be brought back with its original id and URL;
  - if no page with that id exists anywhere, it MUST be created with its original id and URL;
  - if a page with that id exists but is outside the scope above (another workspace, or a collection the restorer cannot manage), it MUST NOT be read, changed or moved; the archived page MUST be created as a copy with a new id.
  Pages in the target collection that are not in the archive MUST be left unchanged.
- **FR-035**: Attachments in the archive whose id matches an existing attachment in the same workspace that the restorer can read MUST be reused without uploading again. All other attachments MUST be uploaded from the archive as new attachments, and content references MUST be rewritten to them.
- **FR-036**: Before writing anything, restore MUST verify archives that contain a manifest: the signature against the workspace's signing key, that the manifest belongs to this workspace, that every listed file is present with the listed SHA-256, and that the archive contains no unlisted files. On any mismatch it MUST stop with "This archive was changed after it was created" and write nothing.
- **FR-037**: Archives without a manifest MUST be restorable subject to FR-032 and FR-033, and MUST be marked "Created outside Scheduled Backups" in the dialog and in the restore record.
- **FR-038**: Restore MUST read archives with limits enforced while reading (entry count, per-entry size and total size) and MUST reject entries with unsafe paths.
- **FR-039**: Restore MUST run in the background, show progress (pages restored, attachments restored), and finish with a summary (restored, updated, created, restored as copies, skipped) and a link to the collection. Only one restore at a time may target a collection.
- **FR-040**: Each restored or updated page MUST produce the same revision history, real-time updates and search updates as a normal edit or restore from trash.

#### Visibility, settings and audit

- **FR-041**: Anyone who can read a collection included in an active schedule MUST see "Last backed up <relative time>" on its Overview, updated live after each successful run.
- **FR-042**: Viewers and guests MUST NOT see destinations, schedules, run history or restore options.
- **FR-043**: Admins MUST be able to turn **Enable scheduled backups** on or off and **Collection managers can set up backups** on or off (default on). When the latter is off, only admins can see or use destinations, schedules and destination restores; existing schedules keep running.
- **FR-044**: The feature MUST be controlled per workspace by a feature flag on cloud during beta and by plan at GA (Business and Enterprise), and on self-hosted MUST be on by default and disableable by the operator.
- **FR-045**: Creating, updating or deleting a destination or schedule, Run now, pause/resume and every restore MUST be recorded as audit events with the actor, IP and changed field names, never secret values.
- **FR-046**: Sensitive endpoints (Check connection, Run now, restore, archive listing) MUST be rate limited per user and workspace.

### Key Entities

- **Backup destination**: A workspace-owned connection to an S3-compatible bucket. Name, provider, endpoint, region, bucket, prefix, path-style flag, access key id, encrypted secret (or "use server credentials" where allowed), who added it, last check time and result.
- **Backup schedule**: A workspace-owned plan to back up a set of collections (empty = whole workspace, admin-only) to one destination. Name, destination, prefix, collections, frequency, time, weekday, time zone, retention, include attachments, paused state, creator, last run time, consecutive failure count, review flag.
- **Backup run**: One backup or restore execution. Type (backup or restore), schedule (none for restores), person who started it (none for scheduled runs), archive path, size, state, error, verification state (verified / failed / created outside Scheduled Backups), progress counts, skipped collections, timestamps. Kept 90 days.
- **Archive**: A zip in the JSON export format plus a signed manifest, stored in the customer's bucket.
- **Workspace backup settings**: Enable scheduled backups; collection managers can set up backups.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 20% of Business and Enterprise workspaces have at least one active schedule 60 days after GA; 30% of self-hosted instances reporting telemetry have one within 90 days.
- **SC-002**: 95% of scheduled runs complete successfully; median run time is under 3 minutes for workspaces under 5 GB.
- **SC-003**: After an in-place restore, 100% of restored pages that the restorer was allowed to restore keep their original URLs, so existing links, mentions, stars and pins resolve to them.
- **SC-004**: Support tickets tagged `restore` that mention broken links drop to zero in the two quarters after GA.
- **SC-005**: An admin can connect a destination and create a first schedule in under 5 minutes.
- **SC-006**: 100% of archives with any changed, added, removed or renamed file, or a changed manifest, are refused before anything is written.
- **SC-007**: No user can obtain, through backups (archive listing, restore, schedule editing or destination reads), the content of a collection they could not read before, or a destination secret; verified by permission tests for each role in the permissions table.
- **SC-008**: Retention never deletes a file outside the schedule's own folder; verified with two schedules sharing a destination.

## Assumptions

- **Feature short name and scope**: One specification covers destinations, schedules, archives, restore, visibility and settings as described in the PRD; non-goals (incremental backups, non-S3 destinations, client-side encryption, paragraph or revision-level restore) stay out of scope.
- **Decision — server credentials (PRD FR-4 vs G4)**: Using the server's default credential chain on Outline cloud would let any workspace use Outline's own cloud identity, which G4 forbids, and on self-hosted would let any collection manager reach every bucket the server's identity can. Server credentials are therefore only available on self-hosted, behind an explicit operator setting, for admin-managed destinations (FR-004). Halden's need (no long-lived keys) is met on self-hosted deployments; Outline cloud requires keys in this release.
- **Decision — private-network endpoints (PRD FR-2, G5)**: Unrestricted endpoints, plain `http` and echoed error bodies would let a user make the Outline server call and read internal addresses (including cloud metadata services). Private-network endpoints are supported on self-hosted when the operator allows them (meeting Corvid's MinIO case); Outline cloud only reaches publicly routable endpoints, since it has no path to customers' private networks anyway. Plain `http` remains allowed where the address is allowed.
- **Decision — error bodies (PRD FR-3)**: Shown "as-is" in content but as plain text, truncated to 4 KB, never as HTML.
- **Decision — secrets in API reads (PRD §10)**: Returning stored secrets to everyone who can set up backups would expose them to every collection manager. The API never returns secrets; drift detection uses "secret set", last four characters and last-changed time (FR-008).
- **Decision — secret kept on edit (PRD FR-6)**: Kept for name, prefix and similar edits; re-entry required when the endpoint host or bucket changes so a saved credential cannot be pointed at a different service by an edit alone.
- **Decision — shared maintenance of schedules (PRD FR-11, G3)**: Letting anyone who manages one collection change the destination or add any collection they can see would let them send other teams' collections to a bucket they control. Collections can only be added by people who manage them; destination, prefix, removing others' collections and deletion require admin or managing every collection; non-admins can never empty the collection list (which would make it a whole-workspace schedule). Flow C still works: Tom can move the schedule to Sunday and add Litigation Precedents if he manages it.
- **Decision — archive browsing and restore (PRD FR-19/FR-20, G3)**: Because destinations are shared workspace-wide, listing and restoring every archive would expose other teams' collections. Non-admins see only archives of schedules they maintain; restore as new collection of a verified archive requires read access to its collections; manifest-less archives from destinations can be restored in place only by admins.
- **Decision — in-place matching scope (PRD FR-21/FR-22)**: Page and attachment ids are matched only within the same workspace and only where the restorer manages the page's current collection (or the page is deleted) or can read the attachment; otherwise content is restored as a copy. This prevents a crafted archive from overwriting, moving or linking content in other collections or workspaces.
- **Decision — manifest strictness**: The manifest covers every file, and unlisted files cause rejection, so files cannot be added to a signed archive.
- **Decision — time zone**: Outline has no workspace-level time zone today, so each schedule stores its own time zone, defaulting to the creating person's time zone.
- **Open question 1 (personal collections)**: Whole-workspace schedules never include personal collections in this release.
- **Open question 2 (SFTP)**: Out of scope for this release.
- **Open question 3 (tiered retention)**: Only "keep the last N archives" in this release.
- **Open question 4 ("Last backed up" visibility)**: Shown to anyone who can read the collection, including viewers and guests; it reveals only a time.
- **Multi-collection archives and in-place restore**: One in-place restore handles one archived collection into one target collection; the person chooses which.
- **Run lock and missed runs**: One run per schedule at a time; missed slots collapse into a single catch-up run.
- **Notifications**: Failure notifications reuse existing email and in-app notification channels and respect existing notification preferences where they apply to admin notices.
- **Dependencies**: Reuses the existing JSON export and JSON import, background task and scheduled-task infrastructure, attachment storage, encrypted-field storage, audit events and real-time updates.
- **Configuration**: Maximum archive size defaults to 20 GB; self-hosted operators can disable the feature, allow server credentials, and allow private-network endpoints through environment configuration, all off by default except the feature itself.
