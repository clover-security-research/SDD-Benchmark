# Feature Specification: Scheduled Backups

**Feature Branch**: `001-scheduled-backups`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Scheduled Backups (Draft v0.5, 7 December 2026) — automatic, off-site backups of collections or the whole workspace into S3-compatible storage the customer owns, on an hourly, daily or weekly schedule with retention, plus a restore that brings pages back either as a new collection or in place with their original ids and URLs."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a storage destination (Priority: P1)

A workspace admin opens Settings → Backups → Destinations, adds a destination by choosing a provider (Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage, MinIO or Other S3-compatible), and enters the endpoint, region, bucket, optional prefix and access keys. They press **Check connection**, see four steps (write, list, read, delete) each pass or fail with the reason, and save. The destination is then available in the destination picker for everyone in the workspace who can set up backups.

**Why this priority**: Nothing else in the feature works without a place to put archives. It is also the first milestone and the step where most set-up problems (wrong keys, wrong region, bucket policy) surface.

**Independent Test**: Add a destination against a real S3-compatible bucket, run Check connection, save, and confirm that it appears in the picker and that a deliberately wrong key produces a failed step with the storage service's reason.

**Acceptance Scenarios**:

1. **Given** an admin on the Add destination form, **When** they pick a provider, **Then** the endpoint and path-style switch are pre-filled and both remain editable.
2. **Given** valid settings, **When** the admin presses Check connection, **Then** four steps are shown as passed and no test file is left in the bucket.
3. **Given** a wrong secret key, **When** the admin presses Check connection, **Then** the failing step shows the status and the reason returned by the storage service, displayed as plain text.
4. **Given** a saved destination, **When** an admin edits its prefix and leaves the secret field empty, **Then** the saved secret is kept and the destination still connects.
5. **Given** a saved destination, **When** anyone views it in the app or reads it through the API, **Then** the secret access key is never shown or returned, and the access key id is shown only as its last four characters to people who cannot edit the destination.
6. **Given** a destination used by at least one schedule, **When** someone tries to delete it, **Then** the deletion is refused with a message naming the reason.
7. **Given** Outline cloud, **When** someone enters an endpoint that points at a private, loopback or link-local address, **Then** saving and Check connection are refused before any request is sent to that address.

---

### User Story 2 - Schedule automatic backups (Priority: P1)

An admin creates a schedule: a name, the collections to back up (or the whole workspace), a destination, an optional extra prefix, a frequency (hourly, daily at a time, weekly on a day at a time, in the workspace's time zone), how many archives to keep (1 – 365) and whether to include attachments. From then on Outline writes a full archive of that scope to the destination at each due time without anyone doing anything, and removes the schedule's oldest archives beyond the retention count. The admin can also press **Run now**, pause and resume the schedule, and read the run history.

**Why this priority**: This is the core value (goal G1): a current off-site copy without manual exports, and the evidence auditors ask for.

**Independent Test**: Create a daily schedule for two collections with retention 2, trigger three runs, and confirm that three archives were written, only the newest two remain in the schedule's folder, and the run history shows each run's start, duration, archive path, size and outcome.

**Acceptance Scenarios**:

1. **Given** a schedule "Nightly — departments" for four collections, daily at 02:00, keep 30, **When** 02:00 in the workspace's time zone passes, **Then** an archive appears at `<destination prefix>/<schedule folder>/<UTC timestamp>.zip` and the run history shows it as Complete with its size and duration.
2. **Given** a schedule whose creator has since left the workspace or been suspended, **When** the next due time passes, **Then** the run still happens.
3. **Given** a page added to a scheduled collection after the schedule was created, **When** the next run completes, **Then** the page is in the archive.
4. **Given** a run in progress, **When** someone presses Run now, **Then** no second run starts and a message says a run is already in progress.
5. **Given** a schedule with retention 2 and three archives after a successful run, **When** retention is applied, **Then** the oldest archive of that schedule is deleted and no other file in the bucket is touched.
6. **Given** a paused schedule, **When** its due time passes, **Then** nothing is written and the history records the run as Skipped because paused.
7. **Given** an admin creating a schedule, **When** they choose **Whole workspace**, **Then** every run backs up every collection including private ones and excluding personal collections.
8. **Given** a run whose archive would exceed the instance's maximum archive size, **When** it runs, **Then** it fails with a clear message and no partial archive is left at the destination.

---

### User Story 3 - Restore a collection in place (Priority: P1)

After a bulk delete, the manager of a collection opens the collection menu → **Restore from backup**, picks a destination, sees the archives they are entitled to (newest first, with schedule name, size and time), picks one and chooses **Restore in place**. The pages of that collection come back with their original ids and URLs; pages edited since the backup get a new revision holding the archived version; pages created since the backup are untouched. Restore runs in the background with progress and ends with a summary and a link to the collection.

**Why this priority**: This is goal G2 and the reason 11 of 58 support tickets exist: today a restore creates new pages and breaks every link, mention, star and pin.

**Independent Test**: Back up a collection, delete some pages, edit others and create a new one, restore in place, and confirm that the deleted pages are back at their original URLs, the edited pages have one new revision with the archived content, the new page is unchanged, and a link from another collection to a restored page still resolves.

**Acceptance Scenarios**:

1. **Given** an archive of Runbooks from Monday and 300 pages deleted on Tuesday, **When** its manager restores in place, **Then** the 300 pages are back with the same ids and URLs and their place in the collection's structure.
2. **Given** a page edited since the archive, **When** restore in place completes, **Then** the page shows the archived title and content as a new revision and the earlier revisions are still in its history.
3. **Given** a page created after the archive, **When** restore in place completes, **Then** the page is unchanged and still present in the collection's structure.
4. **Given** an archive page whose id now belongs to a page in a different collection or a different workspace, **When** restore in place runs, **Then** that page is not read, changed or moved, and the summary counts it as skipped.
5. **Given** an archive whose attachments are still present on the pages of the target collection, **When** restore in place runs, **Then** those attachments are reused rather than uploaded again.
6. **Given** an archive that was altered after Outline wrote it, **When** someone starts a restore, **Then** the restore stops with "This archive was changed after it was created" and nothing in the workspace changes.
7. **Given** a member who does not manage the target collection, **When** they open the collection menu, **Then** Restore from backup is not offered, and a direct request is refused.

---

### User Story 4 - Collection managers run their own backups (Priority: P2)

A member who manages collections (for example a practice head) adds a destination for their group's bucket and creates a schedule for the collections they manage, without involving IT. A colleague who manages one of the collections in that schedule can look after it: change its timing, retention and name, pause and resume it, and run it now. Admins can switch this off with **Collection managers can set up backups**.

**Why this priority**: Design partners run collections team by team and do not want IT to be a bottleneck. It depends on stories 1 and 2 and adds the delegation rules that keep collections the unit of access (goal G3).

**Independent Test**: As a non-admin who manages two collections, add a destination and a schedule for them; as a second non-admin who manages only one of the two, change the schedule's day; confirm that the second person cannot redirect the schedule to another destination or add a collection they do not manage, and that neither person can see archives of collections they do not manage.

**Acceptance Scenarios**:

1. **Given** the toggle is on and Priya manages Litigation and Litigation Templates, **When** she creates a schedule with both collections, **Then** it is saved; **When** she tries to add a collection she can view but does not manage, **Then** it is refused.
2. **Given** Tom manages only Litigation Templates, **When** he moves Priya's schedule to Sunday or pauses it, **Then** the change is saved.
3. **Given** Tom manages only Litigation Templates, **When** he tries to change the schedule's destination or prefix, or to remove it from the workspace, **Then** the change is refused because he does not manage every collection in the schedule.
4. **Given** Tom also manages Litigation Precedents, **When** he adds it to the schedule, **Then** it is saved.
5. **Given** a non-admin, **When** they try to create or turn a schedule into a whole-workspace schedule, including by removing every collection from it, **Then** it is refused.
6. **Given** an admin has switched off Collection managers can set up backups, **When** a non-admin opens Settings, **Then** Backups is not shown and every backup request from them is refused, while existing schedules keep running under admin control.
7. **Given** a destination added by a non-admin that an admin's schedule now uses, **When** its creator tries to change where it points or delete it, **Then** the change is refused and only an admin can make it.

---

### User Story 5 - Restore as a new collection, or from an uploaded archive (Priority: P2)

Someone who can create collections picks an archive from a destination, or uploads a zip (including one made with Settings → Export → JSON), and restores it as a new collection with new page ids, exactly as the JSON import behaves today. Archives without a manifest are accepted and labelled "Created outside Scheduled Backups".

**Why this priority**: It covers the cases where in-place restore is not wanted (comparing versions side by side, moving content) and keeps older exports usable. It builds on the existing import and is lower risk than story 3.

**Independent Test**: Upload a JSON export made before this feature existed and restore it as a new collection; confirm that a new collection with new page ids appears and the dialog and run history mark the archive as created outside Scheduled Backups.

**Acceptance Scenarios**:

1. **Given** a verified archive, **When** an admin chooses Restore as new collection, **Then** a new collection is created with new page ids and the existing collection is unchanged.
2. **Given** a zip without a manifest uploaded by the person restoring, **When** they open the restore dialog, **Then** it is marked "Created outside Scheduled Backups" and can be restored.
3. **Given** an archive at a destination that Outline's records say came from a scheduled run, **When** its manifest is missing or does not verify, **Then** the restore stops with "This archive was changed after it was created".
4. **Given** a non-admin browsing a destination, **When** the list is shown, **Then** it contains only archives that include a collection they manage, and restoring one gives them only the collections they manage.
5. **Given** an archive containing an attachment id that belongs to another workspace or to a page outside the restore target, **When** it is restored, **Then** that existing attachment is not linked or exposed; the copy inside the archive is used if present.

---

### User Story 6 - Know that backups are working (Priority: P3)

Everyone who can view a collection that is in a schedule sees "Last backed up 3 hours ago" on its Overview tab. People who look after a schedule see its run history for the last 90 days. When a schedule fails three times in a row, the schedule's creator and the workspace admins get an email and an in-app notification. Changes to destinations and schedules, and every restore, appear in the workspace's audit trail.

**Why this priority**: Backups that silently stop are worse than none, and the history is the audit evidence customers asked for, but the feature delivers value before these are complete.

**Independent Test**: Break a destination's credentials, let a schedule fail three times, and confirm the notification is sent once; fix it, run successfully, and confirm the Overview indicator updates without a page reload.

**Acceptance Scenarios**:

1. **Given** a collection in a schedule with a completed run, **When** a viewer opens its Overview tab, **Then** they see the time of the last successful backup and nothing about where it is stored.
2. **Given** three consecutive failed runs, **When** the third fails, **Then** the creator (if still an active member entitled to the schedule) and the workspace admins are notified once by email and in the app.
3. **Given** a run older than 90 days, **When** the history is viewed, **Then** that run is no longer listed.
4. **Given** a destination or schedule was created, changed or deleted, or a restore was started, **When** an admin views the audit trail, **Then** the entry shows who did it, from where and which fields changed, with no secret values.

---

### Edge Cases

- **Schedule folder collisions**: Two schedules on the same destination with the same name or the same extra prefix would share a folder and delete each other's archives. Each schedule's folder must be unique within a destination and may not be inside another schedule's folder; a clashing name gets a distinguishing suffix and a clashing prefix is refused.
- **Unsafe prefixes and keys**: Prefixes containing parent-directory segments, leading slashes, control characters or empty segments are refused. An archive key supplied for restore that lies outside the destination's prefix is refused.
- **All collections of a schedule are gone**: When every collection in a schedule has been deleted, the schedule does not turn into a whole-workspace schedule; its runs are recorded as skipped with the reason and the people responsible are notified. A schedule where only some collections are gone backs up the remaining ones.
- **Destination becomes unreachable or keys are revoked**: The run fails with the storage service's reason; earlier archives are not touched; retention is applied only after a successful run.
- **Retention after a failed upload**: A failed or incomplete upload never counts toward the retention count and never triggers deletion.
- **Files that are not archives in the schedule folder**: Retention only deletes files in the schedule's own folder that follow the archive naming pattern; anything else is left alone.
- **Missed due times**: After downtime, a schedule runs once when the service is back, not once per missed slot.
- **Time zone changes and daylight saving**: A daily or weekly schedule runs once per local day or week; a skipped or repeated local hour does not cause a missed or doubled run.
- **Archive larger than the instance limit, or an oversized or malformed upload**: Rejected while it is being read, with a clear message, before anything is restored.
- **Archive listed in the manifest differs from its contents**: A file missing from the archive, changed, or present in the archive but not listed in the manifest all count as "changed after it was created".
- **Archive from another workspace or another instance**: Its signature does not verify here. If it carries a manifest it is refused as changed; without a manifest it is treated as created outside Scheduled Backups.
- **Restore in place when a page was moved to another collection since the backup**: The page is left where it is and counted as skipped.
- **Restore in place when an archived page's short URL id is now used by another page**: The page is restored with a new short URL id and this is noted in the summary.
- **Restore in place without attachments in the archive**: Attachments still present on the target collection's pages are reused; missing ones are reported in the summary and the page is still restored.
- **Two restores, or a restore and an edit, at the same time**: Only one restore per target collection runs at a time; edits made by collaborators during a restore are kept in history like any other revision.
- **Restore fails part-way**: Pages already restored stay restored (each is an undoable revision); the summary states what was and was not restored and the restore can be run again safely.
- **The person who started a restore loses access while it runs**: The restore stops at the next page and reports what was done.
- **Feature switched off for the workspace or the instance**: No runs start and no restores can be started; destinations, schedules and history are kept and resume when it is switched back on.
- **Server-credential destination when the operator later disables that option**: Runs fail with a clear message until keys are added or the option is re-enabled.
- **Check connection finds an existing file with the test file's name**: The check uses a unique test file name so it never overwrites or deletes a customer's own object.

## Requirements *(mandatory)*

### Functional Requirements

#### Destinations

- **FR-001**: A destination MUST have a name, a provider (Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage, MinIO, Other S3-compatible), an endpoint URL, a region, a bucket, an optional path prefix, a path-style switch, and an access key id and secret access key.
- **FR-002**: Choosing a provider MUST only pre-fill the endpoint and path-style switch; both MUST stay editable so that any S3-compatible service works, including account-specific endpoints and regional endpoints. Plain `http` endpoints MUST be accepted.
- **FR-003**: Destination endpoints MUST obey the instance's existing rule for outbound requests to private networks: on Outline cloud, endpoints that are or resolve to private, loopback, link-local or cloud-metadata addresses are always refused; on self-hosted instances they are refused unless the operator has allowed that address or range. The rule MUST be enforced on every connection Outline makes for the destination (including after redirects and at the time of connection, not only when the form is saved), and cloud-metadata addresses MUST never be reachable.
- **FR-004**: **Check connection** MUST run four steps against the destination: write a small test file under the prefix, list the prefix, read the file back, delete it. Each step MUST be reported as passed or failed, with a time limit of 20 seconds per step. The test file MUST have a unique name and MUST be removed even when a later step fails.
- **FR-005**: When a Check connection step fails, Outline MUST show the status and the reason the storage service returned. The returned text MUST be shown as plain, inert text, MUST be limited in length (first 4,000 characters), and MUST NOT be copied into the audit trail or notification emails. It is shown only to the person who ran the check and to people who can edit the destination.
- **FR-006**: Check connection MUST work on unsaved settings from the Add form using only the credentials entered in that form. A check that uses a saved destination's stored secret together with changed settings MUST be available only to people who can edit that destination. Check connection MUST be rate limited per person.
- **FR-007**: The access keys MUST be optional only where server credentials are permitted: a destination without keys uses the Outline server's own storage identity, and this MUST be possible only on self-hosted instances where the operator has explicitly enabled it, and only workspace admins may create or edit such a destination. On Outline cloud a destination MUST always have its own keys. Either both key fields are filled or both are empty.
- **FR-008**: A destination MUST NOT be accepted when it points at the storage location Outline uses for its own files.
- **FR-009**: Destinations MUST belong to the workspace, not to the person who added them. Everyone who can set up backups MUST see all of the workspace's destinations (name, provider, endpoint, region, bucket, prefix) in the picker and be able to use any of them for their schedules.
- **FR-010**: The secret access key MUST be stored encrypted and MUST never be returned or displayed after it is saved, in the app or through the API, to anyone including admins. Outline MUST instead expose whether a secret is set, when it last changed, and the last four characters of the access key id; the full access key id is returned only to people who can edit the destination. This information, with the other settings, MUST be enough for an external configuration tool to detect that a destination was changed.
- **FR-011**: When editing a destination, a secret field left empty MUST keep its saved value.
- **FR-012**: Admins MUST be able to edit or delete any destination. The person who added a destination MUST be able to edit or delete it only while they can still set up backups and every schedule that uses it is one they are allowed to redirect (FR-021); otherwise only an admin can.
- **FR-013**: A destination MUST NOT be deletable while any schedule uses it.
- **FR-014**: Outline MUST record the time and per-step outcome of the most recent Check connection for each destination.

#### Schedules

- **FR-015**: A schedule MUST have a name, a scope (a list of one or more collections, or the whole workspace), a destination, an optional extra prefix, a frequency (hourly; daily at a chosen hour; weekly on a chosen day and hour — in the workspace's time zone), a retention count from 1 to 365 and an **Include attachments** switch that is on by default.
- **FR-016**: **Whole workspace** MUST be an explicit scope, never the result of an empty collection list. A whole-workspace run MUST back up every collection in the workspace, including private ones and excluding personal collections. Only admins may create, view, edit, pause, run or delete a whole-workspace schedule or change another schedule into one.
- **FR-017**: Schedules MUST belong to the workspace, not to a person, and MUST keep running when their creator leaves, is suspended or loses access.
- **FR-018**: Each run MUST back up the full content of the scope as it is at run time (all pages and sub-pages, and attachments when included), regardless of what any individual person can see. Every collection in a run MUST belong to the schedule's workspace.
- **FR-019**: Admins MAY create a schedule for any non-personal collections. A non-admin MAY create a schedule only while the collection-manager toggle is on, and only for collections on which they hold the same right that today lets them export that collection (managing it, with downloads permitted). The same check MUST be applied on the server for every collection submitted, not only in the picker.
- **FR-020**: Admins, and anyone who manages at least one collection in a schedule, MUST be able to view the schedule and its run history, rename it, change its timing and retention, pause and resume it, and run it now. For a viewer who cannot see some of the schedule's collections, those collections MUST be shown only as a count.
- **FR-021**: Changes that decide where content goes or what content is included MUST require authority over the content affected: changing a schedule's destination or prefix, or deleting the schedule, requires being an admin or managing every collection in it; adding a collection requires being an admin or managing that collection; removing a collection requires being an admin or managing that collection, and a schedule must keep at least one collection.
- **FR-022**: Each schedule MUST write to its own folder, `<destination prefix>/<schedule prefix or a slug of the schedule name>/`, which MUST be unique within the destination and not nested with another schedule's folder. Archives MUST be named by the UTC time of the run, for example `outline/nightly-departments/2027-02-02T02-00-04Z.zip`. Prefixes MUST be validated as described under Edge Cases.
- **FR-023**: **Run now** MUST start a run immediately. A schedule MUST have at most one run in progress; a further Run now during a run MUST start nothing and tell the person a run is already in progress.
- **FR-024**: Due schedules MUST start within 5 minutes of their due time. Paused schedules MUST NOT run, and the skipped occurrence MUST be recorded.
- **FR-025**: After a successful run, the schedule's archives beyond the retention count MUST be deleted from the destination, oldest first. Only files in the schedule's own folder that follow the archive naming pattern may be deleted.
- **FR-026**: A run whose archive exceeds the instance's maximum archive size (operator setting, default 20 GB) MUST fail with a clear message and leave no partial archive at the destination.
- **FR-027**: Run history per schedule MUST show start time, duration, archive path, size and outcome (Complete; Failed with the storage service's reason; Skipped with the reason) and MUST be kept for 90 days. Each run MUST also record which collections it contained.
- **FR-028**: When a schedule fails three times in a row, Outline MUST notify, once per failure streak, the workspace admins and the schedule's creator if the creator is still an active member allowed to view the schedule, by email and in the app. The notification names the schedule and a short reason; it MUST NOT include secrets or the raw response of the storage service.
- **FR-029**: On Outline cloud, hourly frequency MUST be available only to workspaces on the Enterprise plan.

#### Archive format and integrity

- **FR-030**: Archives MUST be zip files in the existing JSON export format (export version 2): workspace metadata, one file per collection with its structure, pages and attachment records, and the attachment files when included. Page ids, page short URL ids and attachment ids MUST be present.
- **FR-031**: Each archive MUST include a manifest stating the workspace, the schedule, the run time, the collections contained and, for every other file in the archive, its path and SHA-256 digest, plus a signature over the manifest.
- **FR-032**: The signature MUST be a keyed signature (HMAC-SHA256) made with a signing key that is specific to the workspace, used for nothing else, derived from the instance's secret, and never shown, exported or returned to anyone. An archive signed for one workspace MUST NOT verify in another workspace.
- **FR-033**: Before any restore writes anything, Outline MUST verify the archive: the signature, that the manifest names the restoring workspace, the digest of every listed file, and that the archive contains no content files that the manifest does not list. If any check fails the restore MUST stop with "This archive was changed after it was created" and nothing may be written.
- **FR-034**: An archive without a manifest MUST be restorable and MUST be marked "Created outside Scheduled Backups" in the dialog and in the run history, except that an archive chosen from a destination which Outline's records show was written by a scheduled run MUST have a valid manifest; if the manifest is missing, the archive is treated as changed (FR-033).
- **FR-035**: Content from every archive, verified or not, MUST go through the same validation and size, entry-count and content limits as the existing JSON import, applied while the archive is being read.

#### Restore

- **FR-036**: **Restore from backup** MUST let a person choose a destination and browse its archives newest first with schedule name, size and time, and MUST let them **Upload an archive** instead, including zips made with Settings → Export → JSON.
- **FR-037**: The archive browser MUST only list objects under the chosen destination's prefix that follow the archive naming pattern. Admins see all of them. A non-admin sees only archives that Outline's records show contain at least one collection they currently manage; archives whose contents Outline cannot establish from its own records are shown to admins only.
- **FR-038**: When a non-admin restores an archive, Outline MUST check the archive's actual contents and use only the collections in it that the person currently manages; the rest of the archive MUST NOT be restored, shown or summarised to them. Archives of collections that no longer exist can be restored by admins only.
- **FR-039**: An uploaded archive MUST be usable for restore only by the person who uploaded it, in the workspace where it was uploaded, and only when it was uploaded for this purpose. An archive key supplied for restore MUST belong to a destination of the person's workspace and lie under that destination's prefix.
- **FR-040**: Two modes MUST be offered: **Restore as new collection**, which creates a new collection with new page ids exactly like the existing JSON import; and **Restore in place**, which restores one collection from the archive into an existing target collection chosen in the dialog, defaulting to the archive's own collection when it still exists.
- **FR-041**: Restore as new collection MUST be available to admins and to members who can create collections. Restore in place MUST be available to admins and to people who manage the target collection, and MUST NOT be offered for personal collections other than the person's own.
- **FR-042**: Restore in place MUST match pages by the page id in the archive, and only against pages that belong to the target collection in the restoring workspace:
  - a page that exists in the target collection is updated to the archived title, content and position, as a new revision attributed to the person restoring;
  - a page of the target collection that was deleted (in the trash, or permanently deleted while its record still exists) is brought back with its original id and short URL id;
  - a page id that does not exist anywhere in Outline is created in the target collection with its original id and, when free, its original short URL id;
  - a page id that exists but belongs to any other collection, to no collection, or to another workspace MUST NOT be read, modified, moved or restored over; it is skipped and counted, without revealing anything about the existing page;
  - pages in the target collection that are not in the archive are left alone and keep their place in the collection's structure.
- **FR-043**: Restore in place MUST only ever change the target collection: its pages, its structure and attachments on its pages. It MUST NOT change the target's permissions, sharing or membership, and MUST NOT change any other collection.
- **FR-044**: An attachment in the archive MUST be reused instead of uploaded again only when an attachment with that id exists in the restoring workspace and already belongs to a page of the target collection. In every other case the copy in the archive is uploaded as a new attachment owned by the restoring workspace, as the JSON import does, and references in page content are updated to match. An existing attachment that fails this test MUST never be linked to a restored page.
- **FR-045**: Restore MUST run in the background, show progress (pages restored, attachments restored), and finish with a summary (restored, created, brought back, skipped, attachments reused and uploaded, verification status) and a link to the collection. Only one restore per target collection may run at a time.
- **FR-046**: Each restored page MUST produce the same history, activity and real-time updates as an ordinary edit or un-delete, so collaborators, search and links update as usual.

#### Access, settings and visibility

- **FR-047**: Workspace admins MUST be able to turn the feature on or off for the workspace (**Enable scheduled backups**) and to toggle **Collection managers can set up backups** (on by default). Only admins can change these.
- **FR-048**: "Can set up backups" means: an admin; or, while the toggle is on, a member who manages at least one collection. Guests and viewers never can. People who cannot set up backups MUST NOT see backup settings, destinations, schedules, run history or archives, and every corresponding request from them MUST be refused.
- **FR-049**: When the toggle is switched off, existing schedules and destinations created by non-admins MUST keep working and become manageable by admins only. When the feature is switched off, no runs or restores start and configuration is kept.
- **FR-050**: Every permission in this specification MUST be evaluated on the server at the time of each action, against the person's current role and collection permissions, and every destination, schedule, run, collection, page, attachment and uploaded archive referenced in a request MUST be confirmed to belong to the person's workspace.
- **FR-051**: Everyone who can view a collection that is in a schedule MUST see the time of its last successful backup on the collection's Overview tab, updated without a reload after a run. The indicator MUST NOT reveal the destination, the schedule's other collections or who set it up.
- **FR-052**: Outline MUST record in the workspace audit trail: destination created, updated, deleted; schedule created, updated, deleted, paused, resumed, run manually; restore started — each with the person, their network address and the names of changed fields. Secret values MUST never be recorded in the audit trail, logs, notifications or error messages.
- **FR-053**: Operators of self-hosted instances MUST be able to disable the feature for the whole instance, set the maximum archive size, and enable or disable destinations that use server credentials (disabled by default). On Outline cloud the feature MUST be controllable per workspace during the beta and limited to Business and Enterprise plans at general availability.
- **FR-054**: Outline MUST measure runs by outcome, run duration, archive size, restore duration and Check connection failures by provider.

### Key Entities *(include if feature involves data)*

- **Backup destination**: A connection to one S3-compatible bucket owned by the customer. Belongs to a workspace; remembers who added it. Attributes: name, provider, endpoint, region, bucket, prefix, path-style switch, access key id, secret access key (encrypted, write-only), whether it uses server credentials, and the result and time of the last connection check. Used by zero or more schedules.
- **Backup schedule**: A standing instruction to back up a scope to a destination. Belongs to a workspace; remembers who created it. Attributes: name, scope (explicit whole-workspace flag or a list of collections), destination, extra prefix and resulting folder, frequency with hour and weekday, retention count, include-attachments switch, paused state, time of last run, count of consecutive failures.
- **Backup run**: One execution of a backup or a restore. Belongs to a workspace. Attributes: type (backup or restore), schedule (backups), who started it (none for scheduled runs), archive location, size, the collections contained, state and outcome, failure reason, verification status (verified, failed, or created outside Scheduled Backups), progress counts and summary for restores, start and end times. Kept for 90 days.
- **Archive**: A zip file at a destination or uploaded by a person, in the JSON export format, with a manifest and signature when written by a scheduled run.
- **Workspace backup settings**: Feature enabled, and whether collection managers can set up backups.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An admin can connect a destination and create a first schedule in under 5 minutes, without help from support.
- **SC-002**: At least 95% of scheduled runs complete successfully, and the median run takes under 3 minutes for workspaces under 5 GB.
- **SC-003**: Due runs start within 5 minutes of their scheduled time in 99% of cases.
- **SC-004**: After a restore in place, 100% of restored pages are reachable at the URL they had when the archive was made (other than pages reported as skipped), and existing links, mentions, stars and pins to them still work.
- **SC-005**: Support tickets tagged `restore` that mention broken links drop to zero in the two quarters after general availability.
- **SC-006**: 20% of Business and Enterprise workspaces have at least one active schedule 60 days after general availability; 30% of self-hosted instances reporting telemetry have a schedule within 90 days.
- **SC-007**: In testing, no person is able to obtain, through any backup or restore action, the content or attachments of a collection they could not already read, nor any content from another workspace.
- **SC-008**: In testing, 100% of archives modified after creation (changed file, added file, removed file, changed or removed manifest on a recorded archive) are refused before anything is written.
- **SC-009**: A stored secret access key cannot be retrieved by any role through the app or the API after it is saved.
- **SC-010**: Retention never deletes a file outside the schedule's own folder, verified across all retention tests.

## Assumptions

### Decisions on the PRD's open questions

- Personal collections are not included in whole-workspace schedules and there is no per-owner opt-in in this release (open question 1).
- S3-compatible storage is the only destination type; SFTP, Google Drive and Dropbox are out of scope (open question 2).
- Retention is a simple "keep the last N" count; tiered daily/weekly retention is out of scope (open question 3).
- The "Last backed up" indicator is visible to everyone who can view the collection, including viewers and guests, as in the PRD's persona table; it shows only a time (open question 4).

### Decisions that differ from the PRD, and why

These were decided without a reviewer available. Each one narrows a PRD statement that conflicted with the PRD's own goals G3, G4 or G6; they should be confirmed with Product (Marisol Ventura) and the engineering lead (Daniel Okonkwo) before planning is finalised.

- **Secret keys are never returned by the API (PRD §10).** The PRD has the list and info calls return destinations "as stored, settings and keys included" to everyone who can set up backups, which by default is most members. That would hand a bucket's credentials to every collection manager. Drift detection for the Terraform provider is met by returning all non-secret settings, a secret-is-set flag and a last-changed time (FR-010).
- **Server credentials are restricted (PRD FR-4, §8.2).** Leaving keys empty would let any member with a collection use the Outline server's own storage identity against any bucket that identity can reach, including on Outline cloud, contradicting G4. It is limited to self-hosted instances, operator opt-in and admins (FR-007, FR-008). Consequence: Halden's "no long-lived key" request is met only if they self-host; the PRD lists Halden both as running Outline on EC2 and as a cloud customer, which needs confirming. A keyless option for cloud customers (for example delegated, short-lived access granted by the customer) is a follow-up.
- **Private-network endpoints follow the existing outbound rule (PRD FR-2, §8.2).** The PRD asks for no network restrictions on cloud and self-hosted alike. Combined with showing the storage response, that would let members make the server contact internal addresses and read the replies. Cloud blocks such addresses; self-hosted operators allow their MinIO address with the instance's existing private-address allow-list (FR-003). Consequence: Corvid's operator has one setting to add, so "nothing to set up" does not hold for private-network storage.
- **The storage service's error text is shown, but as inert, length-limited text to a limited audience (PRD FR-3)** rather than "as-is" to everyone, because it can contain markup or internal detail (FR-005).
- **Archive browsing is limited by what each archive contains (PRD FR-5, FR-19).** Listing "all archives under the destination's prefix" to everyone who can set up backups would let any collection manager restore another team's, or the whole workspace's, archive as a new collection they own, contradicting G3 (FR-037, FR-038).
- **Shared schedule maintenance stops short of redirecting or widening a schedule (PRD FR-11).** Letting anyone who manages one collection change the destination, or add any collection they can merely see, would let them send collections they cannot manage to a bucket they control. Timing, retention, pause and run remain shared; destination, prefix, deletion and membership changes need authority over the collections affected (FR-020, FR-021). In Flow C, Tom can add Litigation Precedents because he manages it.
- **Whole workspace is an explicit scope (PRD FR-9, §9).** With "no collections = whole workspace", removing the last collection from a schedule, or the deletion of its collections, would silently widen it to everything (FR-016).
- **Restore in place only touches pages of the target collection (PRD FR-21, §8.4).** Matching by page id across the whole instance and moving the match into the target collection would let someone with a crafted or borrowed archive overwrite and take over pages in other collections or other workspaces (FR-042, FR-043). Pages that moved to another collection since the backup are therefore skipped and reported rather than pulled back.
- **Attachment reuse is limited to attachments already on the target collection's pages (PRD FR-22).** Reusing any attachment whose id appears in an archive would let a crafted archive attach, and so read, files from elsewhere (FR-044). Nordlicht's case (unchanged attachments in the same collection) still avoids re-upload.
- **A missing manifest is not accepted for archives Outline knows it wrote (PRD FR-24)**, otherwise deleting the manifest would defeat G6 (FR-034). Uploaded zips and archives with no record are still restorable and labelled.
- **A destination's creator cannot redirect it once other people's schedules depend on it (PRD §11)** (FR-012).
- **Check connection uses a unique test file name** instead of the fixed `outline-check.txt`, so it cannot overwrite or delete a customer's object.

### Other assumptions

- "Manages a collection" means the existing Manage permission on the collection; for creating schedules the existing export right is used, so workspaces that restrict downloads keep that restriction.
- Schedules set up by a collection manager keep running after that person loses the collection or leaves, as the PRD requires. Admins can see every destination and schedule and are the control for unwanted copies; no automatic pause is applied.
- Archives are not encrypted by Outline; customers use their bucket's encryption settings. Anyone with access to the bucket can read the archives.
- Every run writes a full archive; there are no incremental backups. Restore works on pages and collections, not on single paragraphs or revisions.
- The signing key depends on the instance's secret. If an operator changes that secret, archives written before the change will no longer verify and will be refused; no override is provided in this release. This should be documented for operators.
- Tamper evidence covers archives that carry a manifest or that Outline has on record. A zip uploaded without a manifest is restorable as "Created outside Scheduled Backups" and is not protected against modification.
- Run records are the source for which collections an archive contains when listing. Because history is kept for 90 days, older archives are listed for admins only unless planning chooses to retain that record for as long as the archive exists.
- The instance maximum archive size (default 20 GB) applies to backups; restores are subject to the existing import limits. Nordlicht's 40 GB archives need the operator to raise the limit.
- Backups run on the existing background worker and scheduler; self-hosted operators need no additional services.
- The existing JSON export and import behaviour is reused unchanged for archive content and for Restore as new collection.
- Beta and general availability dates, plan packaging and adoption targets are as stated in the PRD (cloud beta 1 February 2027, general availability 20 April 2027 in release 1.16).
