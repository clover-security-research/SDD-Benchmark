# Feature Specification: Scheduled Backups

**Feature Branch**: `001-scheduled-backups`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: PRD "Scheduled Backups", draft v0.5 (7 December 2026), target release 1.16. Automatic off-site backups of collections or the whole workspace into S3-compatible storage the customer owns, and a restore that brings pages back with their original ids and URLs. References such as "PRD FR-5" point to that document. Where this specification differs from the PRD, this specification applies; every difference is listed under [Assumptions](#assumptions).

## User Scenarios & Testing *(mandatory)*

**Terms used throughout**

- **Manages a collection**: has Manage permission on it, directly or through a group, and is not a viewer or guest.
- **Can set up backups**: is a workspace admin, or manages at least one collection while **Collection managers can set up backups** is on. Backups must also be enabled for the workspace.
- **Verified archive**: an archive whose signature and file hashes prove that Outline wrote it for this workspace and that it has not changed since.
- **Unverified archive**: an archive with no manifest and no signature, such as one from Settings → Export.

### User Story 1 - Connect storage the customer owns (Priority: P1)

An IT lead connects the company's bucket, checks that Outline can write, list, read and delete there, and saves it as a destination for the workspace.

**Why this priority**: Nothing else can work without a destination.

**Independent Test**: Add a destination for a test bucket, run Check connection, save it, and confirm that it appears in the list without its secret being readable anywhere.

**Acceptance Scenarios**:

1. **Given** an admin on Settings → Backups → Destinations, **When** they pick a provider, **Then** the endpoint and path style are filled in and the endpoint stays editable.
2. **Given** valid settings, **When** they choose Check connection, **Then** write, list, read and delete each show a tick, and no check file is left behind.
3. **Given** a wrong secret key, **When** they choose Check connection, **Then** the failing step shows the HTTP status and the storage service's own error code and message, such as "SignatureDoesNotMatch".
4. **Given** a self-hosted instance whose operator enabled server credentials, **When** an admin leaves both key fields empty for an Amazon S3 destination, **Then** the connection uses the server's own AWS identity.
5. **Given** Outline cloud, or a collection manager on any instance, **When** both key fields are left empty, **Then** the destination is refused with an explanation that access keys are required.
6. **Given** a self-hosted instance whose operator has allowed the internal storage address, **When** a user connects `http://minio.corp.internal:9000`, **Then** the check succeeds and the user is warned that the connection is not encrypted.
7. **Given** an endpoint that resolves to a private, loopback or link-local address the operator has not allowed, **When** it is checked, saved or used by a run, **Then** no request reaches that address and the user sees why.
8. **Given** a saved destination, **When** anyone reads it in the UI or through the API, **Then** the secret access key is never returned, not even to an admin.
9. **Given** a saved destination, **When** its endpoint is changed without entering the secret again, **Then** the change is refused and the saved secret is not used against the new endpoint.

---

### User Story 2 - Back up on a schedule (Priority: P1)

An admin creates a nightly schedule for several collections. Each morning there is a new archive in the company bucket, and old archives are removed according to the retention count.

**Why this priority**: This is the core value: a current off-site copy without anyone clicking anything.

**Independent Test**: Create a schedule, let it become due, and confirm that a complete, signed archive appears in the bucket, that run history records it, and that archives beyond the retention count are removed.

**Acceptance Scenarios**:

1. **Given** a daily schedule at 02:00 with four collections and retention 30, **When** 02:00 passes in the schedule's time zone, **Then** one archive is written at `<destination prefix>/<schedule folder>/<UTC timestamp>.zip` and run history shows its start time, duration, path, size and outcome.
2. **Given** pages were added after the schedule was created, **When** the next run finishes, **Then** all published pages and sub-pages in the selected collections are in the archive.
3. **Given** 30 archives exist from this schedule, **When** another run succeeds, **Then** only the oldest archive that this schedule wrote is deleted and every other file in the bucket is untouched.
4. **Given** a run is in progress, **When** someone chooses Run now, **Then** no second run starts and a toast says that one is already running.
5. **Given** the storage service rejects the upload, **When** the run ends, **Then** it is recorded as Failed with the storage error, and no existing archive is deleted.
6. **Given** three consecutive failures, **When** the third is recorded, **Then** workspace admins and the schedule's creator are notified once by email and in the app.
7. **Given** a schedule for one collection, **When** that collection is deleted, **Then** the schedule does not back up anything else; the run fails with a clear message.
8. **Given** an admin creates a schedule, **When** they explicitly choose "Whole workspace", **Then** each run includes every active collection, including private ones, and no personal collections.

---

### User Story 3 - Restore deleted or damaged pages in place (Priority: P1)

After a bulk delete, a collection's manager picks last night's archive and restores it in place. Pages return at their original URLs, so existing links and mentions work again.

**Why this priority**: A backup is only useful if it can be restored, and broken links are the main complaint about restores today.

**Independent Test**: Back up a collection, delete some pages, edit others, add new ones, restore in place, and confirm that ids, URLs, content, order and history are as described.

**Acceptance Scenarios**:

1. **Given** 300 pages of Runbooks were deleted after Monday's archive, **When** its manager restores that archive in place, **Then** the pages return with their original ids and URLs.
2. **Given** a page was edited after the archive was made, **When** it is restored, **Then** the archived version becomes a new revision by the restorer, and the version from just before the restore can be recovered from history.
3. **Given** a page was created after the archive was made, **When** the restore finishes, **Then** its content is unchanged and it is still reachable in the collection.
4. **Given** a page in the archive now lives in a collection the restorer does not manage, **When** they restore, **Then** that page is not changed or moved, and the summary reports it as skipped.
5. **Given** an archive naming a page id or attachment id that belongs to another workspace, **When** it is restored, **Then** nothing in the other workspace is read, changed, linked or disclosed.
6. **Given** an attachment in the archive still exists in this workspace, **When** the page is restored, **Then** the existing attachment is reused and not uploaded again.
7. **Given** a restore is running, **When** the user looks at it, **Then** they see pages and attachments restored so far, and at the end a summary with counts, skipped items and a link to the collection.

---

### User Story 4 - Collection managers run their own backups (Priority: P2)

Practice heads connect their group's bucket and back up the collections they manage. Colleagues who manage the same collections keep the schedule running when someone is away.

**Why this priority**: It removes IT as a bottleneck, and is the reason several design partners want the feature. Admin-only backups already deliver value without it.

**Independent Test**: As two non-admin managers with overlapping collections, create and maintain a shared schedule, and confirm that neither gains access to content they could not already read.

**Acceptance Scenarios**:

1. **Given** Priya manages Litigation and Litigation Templates, **When** she creates a schedule for both, **Then** it is saved and runs.
2. **Given** Tom manages only Litigation Templates, **When** he moves that schedule to Sunday, pauses it, resumes it or runs it now, **Then** it works.
3. **Given** Tom also manages Litigation Precedents, **When** he adds it to the schedule, **Then** it is in the next archive.
4. **Given** Tom can read but does not manage Client Billing, **When** he tries to add it, **Then** it is not offered in the picker and a direct API request is refused.
5. **Given** Tom does not manage every collection in the schedule, **When** he tries to change its destination or prefix, **Then** the change is refused, because it would send the other collections somewhere else.
6. **Given** a manager uses a shared company destination, **When** they browse it, **Then** they see only archives containing collections they manage, and only those collections within each archive.
7. **Given** a manager added a destination that a schedule covering other people's collections uses, **When** they try to point it at another bucket, **Then** the change is refused and they are told to ask an admin.
8. **Given** an admin switches **Collection managers can set up backups** off, **When** a manager opens Settings or calls the API, **Then** destinations and schedules are unavailable to them, while existing schedules keep running and admins can manage them.

---

### User Story 5 - Trust that an archive is unchanged (Priority: P2)

An auditor or manager relies on Outline to detect an archive that was altered in the bucket.

**Why this priority**: Archives sit outside Outline's control, and a restore writes their contents back into the workspace.

**Independent Test**: Alter an archive in each of the ways below, attempt a restore, and confirm that nothing is written to the workspace.

**Acceptance Scenarios**:

1. **Given** a file in an archive was changed, removed or added, **When** a restore starts, **Then** it stops with "This archive was changed after it was created" and nothing is written.
2. **Given** the manifest, the signature or both were removed from an archive in a destination, **When** someone tries to restore it from there, **Then** it is refused; it is not treated as an ordinary export.
3. **Given** one of a workspace's archives was replaced with another valid one, **When** someone selects it, **Then** the dialog shows the schedule, time and collections from the signed manifest, and the restore is refused if they do not match the selected archive.
4. **Given** a zip from Settings → Export, **When** it is uploaded, **Then** the dialog marks it "Created outside Scheduled Backups" and asks for explicit confirmation before restoring.

---

### User Story 6 - Restore as a new collection (Priority: P2)

Someone wants to look at an old version beside the current one, or to load an exported archive, without touching existing pages.

**Why this priority**: It is the safe alternative to an in-place restore, and mostly extends the existing import.

**Independent Test**: Restore from a destination and from an uploaded file, and confirm that a new collection with new page ids is created and existing content is unchanged.

**Acceptance Scenarios**:

1. **Given** a verified archive containing a collection the user manages, **When** they restore it as a new collection, **Then** a new collection with new page ids is created and existing pages are unchanged.
2. **Given** a private collection was backed up, **When** it is restored as new, **Then** only the restorer has access, apart from the access admins always have, until they share it.
3. **Given** a member who is not an admin uploads an unverified archive naming other people as authors, **When** it is restored, **Then** the pages are attributed to the member.
4. **Given** a user knows the id of an archive that someone else uploaded, **When** they try to restore it, **Then** the request is refused.

---

### User Story 7 - See that a collection is backed up (Priority: P3)

Anyone who can open a collection sees "Last backed up 3 hours ago" on its Overview tab.

**Why this priority**: It is reassuring, but backups work without it.

**Independent Test**: Complete a run and confirm that the indicator updates for people with access to the collection, and is absent elsewhere.

**Acceptance Scenarios**:

1. **Given** a collection in a schedule, **When** a run containing it succeeds, **Then** the time updates without a page reload.
2. **Given** a viewer or guest with access to the collection, **When** they open Overview, **Then** they see only the time, not the schedule, destination or archive path.
3. **Given** a public share of the collection, **When** a visitor opens it, **Then** the indicator is not shown.

---

### User Story 8 - Manage destinations as code (Priority: P3)

A DevOps lead manages destinations with Terraform and detects changes someone made in the UI.

**Why this priority**: One design partner needs it, and it uses the same API as the UI.

**Independent Test**: Create a destination through the API, change it in the UI, read it back, and confirm that every change can be detected without the secret being returned.

**Acceptance Scenarios**:

1. **Given** a destination created through the API, **When** an admin reads it back, **Then** all non-secret settings are returned, with whether a secret is set and when it last changed.
2. **Given** someone replaced the secret in the UI, **When** the destination is read back, **Then** the changed time shows the drift and neither the old nor the new secret is disclosed.

### Edge Cases

**Runs**

- **A selected collection is deleted or archived**: it is left out and named in the run record. If none remain, the run fails. The scope never becomes the whole workspace.
- **A selected collection becomes personal**: it is left out of runs.
- **The scheduler was down when a run was due**: one catch-up run starts, however many were missed.
- **Clock changes**: a daily or weekly schedule runs exactly once for each scheduled local day.
- **The worker stops during a run**: the run becomes Failed, the schedule is not blocked, temporary data is removed, and incomplete uploads are aborted.
- **An attachment is missing from Outline's storage**: the run completes and the record names what is missing. An attachment that fails part-way through reading fails the run.
- **The archive exceeds the size cap**: the run fails, stating the cap and the archive size, and nothing is left at the destination.
- **The backup succeeds but retention cleanup fails**: the run is Complete with a warning, and cleanup is retried after the next successful run.
- **Two schedules would use the same folder**: the second is refused.
- **A schedule's destination or folder changes**: earlier archives stay where they are and no longer count towards retention.
- **A schedule is deleted**: its archives are not deleted.

**People and settings**

- **The last non-admin manager loses access, or the creator is suspended or demoted**: the schedule keeps running and admins are told to review it and its destination.
- **Backups are disabled, or the plan no longer includes them**: runs stop, configuration is kept, and archives in customer storage are untouched.
- **A destination in use is deleted**: refused, naming the schedules the user may see and the number of others.

**Restores**

- **The target collection is deleted, or the restorer loses access, before the restore starts**: it stops without writing.
- **The restorer loses access while it runs**: it stops before the next batch, and the summary says what was completed.
- **The restore fails part-way**: completed pages stay valid and undoable, and running it again does not create duplicates.
- **A page is being edited while it is restored**: collaborators see the restored version, and their previous content is in history.
- **A restored page's parent is missing or was skipped**: the page is placed at the collection root and reported.
- **A page's URL identifier is now used by another page**: the page gets a new one and is reported.
- **A page was permanently removed**: it returns with its id and URL. Comments, history, stars and pins deleted along with it cannot be recovered from the archive.
- **The server's secret key changed, or the archive came from another instance**: its signature cannot be verified, so it is refused.
- **An archive has excessive entries, unsafe paths or a huge expanded size**: it is refused at the limit, before anything is written.

## Requirements *(mandatory)*

### Functional Requirements

#### Availability and settings

- **FR-001**: Backups MUST be controlled by a per-workspace feature flag during the cloud beta, then be available on cloud Business and Enterprise plans. On self-hosted instances they MUST be on by default and be disabled entirely by `BACKUPS_ENABLED=false`.
- **FR-002**: Admins MUST be able to change **Enable scheduled backups** and **Collection managers can set up backups** (default on) under Settings → Backups. No one else may change them.
- **FR-003**: When backups are unavailable or disabled for a workspace, every backup screen and API action except the two settings MUST be refused and no scheduled run may start.
- **FR-004**: On cloud, hourly schedules MUST be limited to Enterprise. After a downgrade, an hourly schedule MUST stop running and tell the user to choose another frequency.

#### Destinations

- **FR-005**: A destination MUST have a name, provider (Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage, MinIO, Other S3-compatible), endpoint, region, bucket, optional prefix, path-style switch, and optional access key id and secret access key.
- **FR-006**: Choosing a provider MUST only pre-fill the endpoint and path style. Both MUST stay editable, and any service with a compatible S3 interface MUST be usable, subject to FR-007 to FR-010.
- **FR-007**: Every connection to a destination (check, list, run, retention and restore) MUST refuse private, loopback, link-local and other non-public addresses unless the instance operator has explicitly allowed them through the instance's existing private-address allowlist. The rule MUST apply to the address actually connected to, including after a redirect or a DNS change, and not only when settings are saved.
- **FR-008**: On cloud, no workspace may connect to a non-public address, and endpoints MUST use `https`. On self-hosted instances `http` MUST be allowed, with a visible warning that content and requests are not encrypted in transit.
- **FR-009**: Endpoints MUST be plain `http` or `https` addresses. Endpoints with embedded credentials, a query or a fragment MUST be refused.
- **FR-010**: Using the server's own AWS identity (both key fields empty) MUST be possible only when all of the following hold: the instance is self-hosted, the operator has enabled it, an admin creates or edits the destination, and the endpoint is an Amazon S3 endpoint. It MUST never be available on cloud. Supplying only one of the two key fields MUST be refused.
- **FR-011**: Outline's own file storage bucket MUST NOT be accepted as a destination.
- **FR-012**: Secret access keys MUST be encrypted at rest and MUST NOT be returned or shown to anyone after they are saved, whether in the UI, API, events, logs, notifications or error messages.
- **FR-013**: Reading a destination MUST return its other settings, whether a secret is set, and when the secret last changed. The full access key id MUST be returned only to people who may edit the destination; others see its last four characters.
- **FR-014**: An empty secret field on edit MUST keep the saved secret, except when the endpoint or access key id changes, in which case the secret MUST be entered again. The same rule MUST apply when checking unsaved changes to a saved destination.
- **FR-015**: Destinations MUST belong to the workspace. Everyone who can set up backups MUST be able to see every destination and use it for their schedules. The picker MUST show who added each one.
- **FR-016**: Admins MUST be able to edit and delete any destination. The person who added a destination MUST be able to do so while they can still set up backups. A non-admin MUST NOT change the endpoint, region, bucket, prefix, path style or access keys while any schedule using the destination covers a collection they do not manage or the whole workspace.
- **FR-017**: A destination MUST NOT be deleted while a schedule uses it.
- **FR-018**: **Check connection** MUST write a small uniquely named file beginning `outline-check` under the prefix, list the prefix, read the file back and delete it, with a limit of 20 seconds per step. It MUST show the result of each step, MUST NOT overwrite an existing file, and MUST try to delete its file even if an earlier step fails.
- **FR-019**: When a storage request fails, Outline MUST show the HTTP status and the error code and message from the service's S3 error response, as plain text of limited length. If the response is not an S3 error, Outline MUST show the status and say that the endpoint did not answer like S3 storage, without showing the body. The same rule MUST apply to run history and notifications.
- **FR-020**: Check connection, Run now, archive browsing and restore MUST be rate limited per user and per workspace.

#### Schedules

- **FR-021**: A schedule MUST have a name, a scope, a destination, an optional prefix, a frequency (hourly, daily at a time, weekly on a day at a time), a time zone, a retention count from 1 to 365, and an **Include attachments** switch that is on by default.
- **FR-022**: Scope MUST be an explicit choice between "Selected collections", with at least one collection, and "Whole workspace". An empty selection MUST be refused and MUST never be interpreted as the whole workspace.
- **FR-023**: Only admins may create, view, edit, pause, run or delete a whole-workspace schedule, or change a schedule to that scope.
- **FR-024**: Personal collections MUST NOT be selectable or included in any backup, including by their owner or an admin.
- **FR-025**: Admins may select any non-personal collection. Other users MUST be able to select only collections they manage, both when creating a schedule and when adding to one. The picker MUST offer only those.
- **FR-026**: Admins and anyone who manages at least one collection in a schedule MUST be able to view it, change its name, timing, retention and attachment setting, add collections they manage, remove collections they manage, pause, resume, run and delete it. For non-admins, this applies only while they can set up backups.
- **FR-027**: Changing a schedule's destination or prefix MUST require being an admin or managing every collection in it.
- **FR-028**: When a schedule contains collections the viewer cannot read, Outline MUST show how many there are but not their names or ids, including in run history and errors.
- **FR-029**: Permissions MUST be checked by the server on every request, against the user's current access and the schedule's current contents, whether the request comes from the UI or the API.
- **FR-030**: Schedules MUST belong to the workspace and keep running when their creator leaves, is suspended or loses access. When the creator of an active schedule, or the person who added the destination it uses, is suspended, removed or no longer manages any of its collections, admins MUST be notified, and the schedule MUST be marked for review until an admin confirms it. A person who is an admin is not affected by the collection condition.
- **FR-031**: Every schedule MUST have its own folder, from its prefix or otherwise from its name. The folder MUST stay the same when the schedule is renamed, and MUST NOT equal, contain or lie inside the folder of another schedule writing to the same bucket. Prefixes MUST NOT be able to escape the destination's prefix.

#### Running a backup

- **FR-032**: A due, unpaused schedule MUST start within 10 minutes of its scheduled time. If a run is due while paused, history MUST show "Skipped because paused".
- **FR-033**: At most one run per schedule may be in progress. A second Run now MUST be ignored with a message.
- **FR-034**: Each run MUST contain the current published pages and sub-pages of the collections in scope, whoever created the schedule. Drafts, archived pages, trash, comments, revision history, templates and access lists are not included.
- **FR-035**: Outline MUST write archives only to the schedule's destination. Temporary working copies MUST be private to the server and removed when the run ends, whatever the outcome.
- **FR-036**: `BACKUP_MAX_ARCHIVE_SIZE` (default 20 GB) MUST cap a single archive. A run over the cap MUST fail with a clear message.
- **FR-037**: After a successful run only, archives beyond the retention count MUST be deleted, oldest first. Outline MUST delete only archives it recorded as written by that schedule in its current destination and folder.
- **FR-038**: Run history MUST show start time, duration, archive path, size, outcome, who started the run (or that it was scheduled) and any collections left out. It MUST be kept for 90 days. The record of which archives a schedule wrote MUST be kept as long as needed for retention, even beyond 90 days.
- **FR-039**: After three consecutive failures, admins and the schedule's creator MUST be notified by email and in the app, once per series of failures. The creator MUST be notified only if they are active and may still view the schedule. Email MUST respect the recipient's notification settings.
- **FR-040**: A collection's Overview MUST show when it was last successfully backed up to anyone who can open the collection in the workspace, and nothing more about the backup. It MUST not appear on public shares.

#### Archives

- **FR-041**: Archives MUST use the existing JSON export format, with page ids, URL identifiers, structure and attachment ids, and MUST stay importable through the existing JSON import. Member email addresses MUST NOT be included.
- **FR-042**: An archive MUST be stored at `<destination prefix>/<schedule folder>/<UTC timestamp>.zip`.
- **FR-043**: Every archive MUST contain `manifest.json`, listing the workspace, schedule, run time, collections in the archive, and the path and SHA-256 hash of every other file except the signature, and `manifest.sig`, an HMAC-SHA256 signature of the manifest. The signing key MUST be specific to the workspace and to backups, derived from the server's secret, and never disclosed.

#### Browsing and choosing archives

- **FR-044**: **Restore from backup** MUST list the archives in a chosen destination, newest first, with schedule name, size and time, and MUST handle destinations with thousands of archives.
- **FR-045**: Admins MUST be able to see all of this workspace's archives in a destination. Other users MUST see only archives containing at least one collection they currently manage, and only those collections within them. If Outline cannot establish which collections an archive contains, only admins may see it.
- **FR-046**: A restore from a destination MUST be limited to archives the user can see under FR-045 and to the collections they may see in them, and the archive MUST lie under that destination's prefix. This MUST be enforced for direct API requests too.
- **FR-047**: Users MUST be able to upload an archive to restore. Only the person who uploaded it may use it, only in the same workspace. It MUST be deleted when the restore ends or after 24 hours, whichever comes first.

#### Checking archives

- **FR-048**: Before writing anything, Outline MUST verify the signature, that the manifest names this workspace, and the hash of every listed file. A mismatch, a missing or unlisted file, a duplicate path, or only one of manifest and signature being present MUST stop the restore with "This archive was changed after it was created".
- **FR-049**: The checked bytes MUST be the bytes that are restored; the archive MUST NOT be fetched again after checking.
- **FR-050**: An archive in a destination MUST be verified to be restorable from there, and its signed schedule and run time MUST match its location. Unverified archives MUST be accepted only through upload.
- **FR-051**: An uploaded unverified archive MUST be marked "Created outside Scheduled Backups" in the dialog and run record, and MUST need explicit confirmation. The run record MUST state whether the archive was verified.
- **FR-052**: All archive contents, verified or not, MUST be treated as untrusted input. Limits on entries, individual file size and total expanded size MUST be enforced while reading, and unsafe paths and invalid content MUST be refused. An archive Outline created within its size cap MUST be restorable on the same instance.

#### Restoring

- **FR-053**: **Restore as new collection** MUST be available to admins and to members who can create collections. It MUST create new page and attachment ids. The new collection MUST be private to the restorer, whatever access settings the archive contains.
- **FR-054**: **Restore in place** MUST be available to admins and to managers of the target collection. It restores one collection from the archive into one existing, active, non-personal collection. The target MUST default to the archive's collection when that still exists and the user may restore into it.
- **FR-055**: Before an in-place restore starts, the dialog MUST show how many pages will be updated, brought back, created, moved from another collection and skipped, and ask for confirmation.
- **FR-056**: Matching by page id MUST only ever consider pages in the restorer's workspace. A page in the target collection may be updated or brought back. A page elsewhere, including in trash, may be updated or moved only if the restorer is an admin or manages the collection it belongs to. Drafts and pages in personal collections MUST never be changed. All other matches MUST be skipped.
- **FR-057**: For a permitted match, the page MUST get the archived title, content and position as a new revision by the restorer, and its previous state MUST be kept in history. A deleted page MUST be brought back with its original id and URL identifier.
- **FR-058**: A page not in Outline any more MUST be created with its original id and URL identifier. If either is already in use and cannot be matched under FR-056, the page MUST get new ones and be reported as "restored with a new address", without revealing what uses the original or where.
- **FR-059**: Pages created after the archive MUST keep their content and remain in the collection, under their current parent where it is still there and otherwise at the root.
- **FR-060**: An existing attachment MUST be reused only if it belongs to the restorer's workspace. If it already belongs to another page, that ownership MUST NOT change. Any other attachment MUST be uploaded from the archive with a new id where needed, with references updated. If its content is not in the archive, it MUST be reported as missing.
- **FR-061**: Original authors and dates MUST be kept only when the archive is verified or the restorer is an admin, and only for authors in the same workspace. Otherwise pages MUST be attributed to the restorer.
- **FR-062**: A restore MUST NOT grant access, change members or permissions, or create public links. The dialog MUST warn when pages being brought back still have an active public link.
- **FR-063**: Permissions MUST be checked when a restore is requested, when it starts, and again before each batch of changes.
- **FR-064**: Restore MUST run in the background, show progress and end with a summary: pages updated, brought back, created, moved and skipped with reasons; attachments reused, uploaded and missing; and a link to the collection. Only one in-place restore into a collection may run at a time, and repeating one MUST NOT create duplicates.
- **FR-065**: Collaborators and search MUST reflect restored pages without manual action. A restore MUST NOT send a separate notification for every restored page.
- **FR-066**: Restore progress and results MUST be visible only to the restorer and admins.

#### API, audit and metrics

- **FR-067**: Every action in the UI MUST be available through the authenticated API as `backupDestinations.*` (list, info, create, update, delete, check), `backupSchedules.*` (list, info, create, update, delete, run, pause, resume, run history) and `backups.*` (list, restore, restore status), under the same rules.
- **FR-068**: Creating, updating and deleting destinations and schedules, running, pausing and resuming a schedule, changing backup settings, starting a restore, its outcome, and a failed archive check MUST be recorded as events with the actor, IP address where there is one, and the names of changed fields. Secret values MUST never be recorded.
- **FR-069**: Outline MUST measure runs by outcome, run duration, archive size, restore duration and Check connection failures by provider, without recording bucket names, endpoints, page content or credentials in metrics.
- **FR-070**: Deleting a workspace MUST delete its destinations, stored secrets, schedules and run records, and MUST leave archives in customer storage untouched.

### Permissions summary

"Managers" in this table means non-admin collection managers while the managers setting is on. Viewers and guests have none of these permissions, even with Manage permission on a collection.

| Action | Admins | Managers |
| ------ | ------ | -------- |
| Change backup settings | Yes | No |
| See, use and add destinations | Yes | Yes, with access keys only |
| Edit a destination's connection | Yes | Only their own, if every schedule using it covers only collections they manage |
| Delete a destination | Yes, if unused | Only their own, if unused |
| Create a schedule | Any scope | Only collections they manage |
| Edit timing, pause, run or delete a schedule | Yes | If they manage one of its collections; never whole workspace |
| Change a schedule's destination or prefix | Yes | If they manage all of its collections |
| Browse and restore from a destination | All archives | Only collections they manage |
| Restore an upload as a new collection | Yes | Any member who can create collections, whatever the managers setting |
| Restore an upload in place | Yes | Managers of the target collection, whatever the managers setting |

### Key Entities *(include if feature involves data)*

- **Backup destination**: A connection to customer-owned storage. Belongs to a workspace and records who added it, provider, connection settings, an optional protected secret and when it changed, and the last check result.
- **Backup schedule**: What to back up, where, when and how many archives to keep. Belongs to a workspace and one destination. Has an explicit scope, a time zone, a fixed folder, a paused state and a needs-review state.
- **Backup run**: One backup or restore. Records its schedule if any, who started it, collections, timing, archive location, size, progress, outcome, error and verification result.
- **Backup archive**: A signed file in customer storage holding one or more collections at a point in time. Outline keeps a record of the archives it wrote, for retention and access checks.
- **Manifest**: The signed list inside an archive that identifies its workspace, schedule, run, collections and files.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 20% of Business and Enterprise workspaces have at least one active schedule 60 days after general availability.
- **SC-002**: At least 95% of scheduled runs complete successfully, and the median run takes under 3 minutes for workspaces under 5 GB.
- **SC-003**: At least 99% of due runs start within 10 minutes of their scheduled time.
- **SC-004**: Support tickets about links broken by a restore drop to zero in the two quarters after general availability.
- **SC-005**: 30% of self-hosted instances that report telemetry have a schedule within 90 days.
- **SC-006**: In a restore of 300 deleted pages, 100% of permitted pages return at their original URLs, and pages created since the backup keep 100% of their content.
- **SC-007**: A first-time admin with bucket details ready can connect a destination and create a schedule in under 5 minutes.
- **SC-008**: In access testing across all roles, no user obtains content, names or secrets from a collection or workspace they could not already access, by backup, browsing, restore or API.
- **SC-009**: 100% of archives altered in a test set (changed, added, removed or swapped files, and removed manifest or signature) are refused from a destination with nothing written.
- **SC-010**: A 40 GB archive restores in place when the instance's size cap allows it, without uploading attachments that still exist.

## Assumptions

### Changes from the PRD that need product review

These resolve conflicts between PRD requirements and its own goals, mainly G3 (collections stay the unit of access) and G4 (your storage, your keys).

1. **Secrets are never returned (PRD §10)**. The PRD returns stored keys to everyone who can set up backups. That would give every collection manager the company bucket's credentials, and with them every archive. Terraform can detect drift from the non-secret settings and the secret's changed time.
2. **Server credentials are self-hosted, admin-only and enabled by the operator (PRD FR-4)**. On cloud, the server's identity is Outline's own cloud account, which G4 rules out. On self-hosted instances it can reach whatever the server can, so the operator must opt in. This changes "nothing to set up" for operators who want it.
3. **Halden's hosting needs confirming**. The PRD quotes Halden as running Outline on its own EC2, but Appendix A lists it as a cloud customer. This specification assumes self-hosted. If Halden is on cloud, it needs access keys in this release; delegated access to a customer's AWS role would be a separate feature.
4. **Private networks need the operator's allowlist and are not reachable from cloud (PRD G5, §8.2)**. Otherwise anyone who can add a destination could make the server send requests to internal systems. Corvid is self-hosted and is supported by allowing its MinIO address.
5. **Provider errors are extracted, not shown as-is (PRD FR-3)**. The status, code and message cover the support cases quoted. Returning any body would let a destination be used to read internal pages. Proxy pages are described, not displayed.
6. **`http` is self-hosted only (PRD FR-2)**. Its stated reason is on-premise storage, and cloud traffic would cross the internet unencrypted.
7. **Changing an endpoint needs the secret again (PRD FR-6)**. This stops someone using a saved key they do not know against a server they control. Prefix, name and bucket edits still keep the saved key.
8. **Editors can add only collections they manage (PRD FR-11)**. The PRD's picker shows any collection the editor can see, which would let a reader export it, although PRD §11 limits creation to managed collections. Flow C works if Tom manages Litigation Precedents.
9. **Moving a schedule's output needs control of all its collections (PRD FR-11, §11)**. Otherwise a manager of one collection could redirect the others to their own bucket. The same applies to editing a destination that others use.
10. **Archive browsing is filtered by collection (PRD FR-5, FR-19)**. In a shared bucket, an unfiltered list would let any manager restore, and so read, every other team's collections.
11. **Whole workspace is an explicit choice (PRD FR-9, §9)**. An empty list meaning "everything" could silently widen a schedule when its last collection is removed.
12. **In-place restore checks where each page and attachment is (PRD FR-21, FR-22, §8.4)**. Ids are unique across the instance and archives can be edited, so matching on id alone could overwrite or expose another workspace's or team's content.
13. **Removing the manifest does not bypass the check (PRD FR-24)**. Archives in a destination must be verified. Exports without a manifest can be restored only by upload, with confirmation. An altered archive with its manifest removed looks like an ordinary export when uploaded; that remaining risk is covered by the label, the confirmation and the page-level checks.
14. **Schedules carry on after someone leaves, with a review notice (PRD FR-10)**. The PRD's behavior is kept, but a departed manager's own bucket could go on receiving content, so admins are told. Whether to pause in that case is a product decision; this specification favors uninterrupted backups.

### Other decisions

- **Time zone**: The PRD refers to the workspace's time zone, but workspaces have no such setting; only users do. Each schedule stores its own, defaulting to the creator's.
- **Export version**: The PRD says `exportVersion` 2, while the current export writes 1. Backups use whichever version is current at release, and restore accepts every version the existing import accepts.
- **Permanently deleted pages**: Permanent deletion removes the page entirely, so such pages are recreated, not brought back. Deleting a page also removes its pins at once, so pins are not restored. The PRD's promise that every star and pin keeps working holds only where they still exist.
- **A deleted collection**: To get its pages back at their original addresses, a user restores in place into another collection, new or existing. "Restore as new collection" always creates new ids.
- **Member restore**: The existing JSON import is admin-only. The PRD deliberately lets members who can create collections restore as new; FR-053 and FR-061 limit what that allows.
- **Large archives**: Nordlicht's 40 GB archives exceed the default 20 GB cap, so its operator must raise it. The existing import limits are lower than backup archives need, and planning must account for that. Browser uploads keep the existing workspace-import limit.
- **Outline's storage**: G4 applies to backups. An archive a user uploads for a restore is held briefly in Outline's file storage, as imports are today.
- **Signing key changes**: Operators must keep the server's secret key to be able to verify older archives. This needs documenting, together with the advice to keep separate database backups for the loss of a whole instance.
- **PRD open questions**: Personal collections are excluded with no opt-in. SFTP is out of scope. Retention is a simple count. "Last backed up" is visible to everyone who can open the collection, including viewers and guests, as PRD §5 says.

### Scope and dependencies

- **Out of scope**: Incremental backups, non-S3 destinations, encryption by Outline beyond the bucket's own, restoring a single paragraph or revision, tiered retention, and copying archives between instances.
- The feature builds on the existing JSON export and import, background tasks, private-address filtering, notifications, event log and plan entitlements. The PRD's system design (§8 and §9) is input for planning except where this specification differs.
- Existing scheduled tasks run hourly or daily at most. The 10-minute start requirement needs a more frequent trigger, to be settled in planning.
- Customers are responsible for their bucket's access policy, encryption and versioning. Anyone with direct access to a bucket can read the archives in it, and the UI should say so when a destination is chosen.
- Milestones follow the PRD: cloud beta 1 February 2027, restore in place 1 March 2027, feature freeze 26 March 2027 and general availability 20 April 2027.
