# Feature Specification: Scheduled Backups

**Feature Branch**: `001-scheduled-backups`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD: Scheduled Backups, Draft v0.5 (7 December 2026). Automatic, off-site backups of collections or the whole workspace into S3-compatible storage the customer owns, on an hourly, daily or weekly schedule, and a restore that brings pages back with their original ids and URLs."

References such as "PRD FR-11" point to the source PRD. Where this specification departs from the PRD, the requirement is marked **(changed from PRD)** and the reason is recorded under [Assumptions](#assumptions).

**Terms**

- **Manager of a collection**: someone with the Manage permission on it, directly or through a group.
- **Can set up backups**: workspace admins, and, while **Collection managers can set up backups** is on, members who manage at least one non-personal collection. Viewers and guests never can, whatever permission they hold on a collection.
- **Personal collection**: a collection that belongs to one user. Admins cannot read other people's personal collections.
- **In-place restore**: a restore that puts pages back under their original ids and URLs in an existing collection.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect storage the workspace owns (Priority: P1)

An IT lead connects a bucket their company owns, checks that Outline can write, list, read and delete in it, and saves it as a destination for the workspace.

**Why this priority**: Nothing can be backed up without a destination. It also carries the highest security risk, because Outline connects to an address a customer typed in and holds the customer's keys.

**Independent Test**: Add a destination for a test bucket, run Check connection, save it, and read it back through the API. This proves that storage can be connected safely before any schedule exists.

**Acceptance Scenarios**:

1. **Given** an admin on Add destination, **When** they choose a provider, **Then** the endpoint and path style are pre-filled and stay editable.
2. **Given** valid settings and keys, **When** they run Check connection, **Then** the write, list, read and delete steps each show a tick, and the check file is gone from the bucket.
3. **Given** a wrong secret key, **When** they run Check connection, **Then** the write step fails and shows the HTTP status with the storage service's error code and message, such as "SignatureDoesNotMatch".
4. **Given** Outline cloud, **When** someone enters an endpoint that is, resolves to, or redirects to a private, loopback or link-local address, **Then** the connection is refused, no request reaches that address, and the message says that the address is not allowed.
5. **Given** a self-hosted instance whose operator has allowed the storage server's internal address, **When** a user connects `http://minio.corp.internal:9000`, **Then** the check succeeds and the form warns that traffic is not encrypted.
6. **Given** a self-hosted instance whose operator has enabled server credentials, **When** an admin leaves both key fields empty for an Amazon S3 destination, **Then** the check uses the server's own AWS identity.
7. **Given** Outline cloud, or a user who is not an admin, **When** both key fields are left empty, **Then** the destination cannot be checked or saved, and the form explains that keys are required.
8. **Given** a saved destination, **When** anyone reads it through the UI or the API, **Then** the secret access key is not in the response in any form. The response says whether a secret is saved and when it last changed.
9. **Given** a saved destination, **When** its editor changes only the name or prefix and leaves the secret empty, **Then** the saved secret is kept. **When** they change the endpoint, bucket or access key id, **Then** the secret must be entered again.

---

### User Story 2 - Back up on a schedule (Priority: P1)

An admin schedules a nightly backup of several collections, or of the whole workspace, and can later show auditors a history of completed runs.

**Why this priority**: This is the core value of the feature: a current off-site copy without anyone clicking anything.

**Independent Test**: Create a daily schedule, let a run come due (or use Run now), and compare the archive in the bucket with the collection. Exceed the retention count and confirm that only the oldest archives of that schedule are removed.

**Acceptance Scenarios**:

1. **Given** a daily 02:00 schedule for four collections, **When** 02:00 passes in the workspace's backup time zone, **Then** one archive containing exactly those four collections appears in the schedule's folder, and the history shows its path, size, duration and Complete.
2. **Given** pages and sub-pages added after the schedule was created, **When** the next run finishes, **Then** they are in the archive.
3. **Given** a whole-workspace schedule, **When** it runs, **Then** the archive holds every active collection, including private ones, and no personal collections.
4. **Given** a schedule for selected collections, **When** every selected collection has been deleted or removed, **Then** the next run fails with a clear message and never widens to the whole workspace.
5. **Given** a schedule that keeps 30 archives, **When** run 31 completes, **Then** that schedule's oldest archive is deleted and every other file in the bucket is untouched.
6. **Given** a run in progress, **When** someone chooses Run now, **Then** no second run starts and a toast explains why.
7. **Given** three consecutive failed runs, **When** the third fails, **Then** admins and the schedule's creator are notified by email and in the app.
8. **Given** the schedule's creator is suspended, **When** the next run is due, **Then** it still runs.

---

### User Story 3 - Restore in place without breaking links (Priority: P1)

After a bulk delete, a collection manager picks last night's archive and restores it in place. Deleted pages return at their original URLs, edited pages get a revision that can be undone, and newer pages are left alone.

**Why this priority**: Broken links after a restore are the main reported pain, and a backup that cannot be restored properly has little value.

**Independent Test**: Back up a collection, then delete, edit, move and add pages, and restore in place. Check ids, URLs, links, stars, pins, revisions and the untouched new pages. Repeat with pages now in a collection the restorer does not manage.

**Acceptance Scenarios**:

1. **Given** 300 pages deleted since the archive was made, **When** the manager restores in place, **Then** all 300 return with their original ids and URLs, and existing links, mentions, stars and pins to them work.
2. **Given** a page edited since the archive, **When** it is restored, **Then** the version before the restore stays in history and can be brought back.
3. **Given** pages created since the archive, **When** the restore finishes, **Then** they are unchanged and still reachable in the collection.
4. **Given** an archived page that has since moved to a collection the restorer does not manage, **When** they restore in place, **Then** that page is not changed, moved or revealed, and the summary lists it as skipped.
5. **Given** an archive that names a page id belonging to another workspace, **When** it is restored, **Then** the other workspace's page is not read, changed or disclosed, and the archived page is created with a new id.
6. **Given** the restorer loses the Manage permission after starting a restore but before it begins writing, **When** the restore starts processing, **Then** it stops and writes nothing.

---

### User Story 4 - Trust what is being restored (Priority: P2)

Someone restoring an archive learns whether it is exactly what Outline wrote, was changed afterwards, or came from somewhere else.

**Why this priority**: The bucket is outside Outline's control. Without this check, anyone with bucket access could use a restore to plant content in Outline.

**Independent Test**: Restore an intact archive, then copies with one file edited, one file added, the manifest removed, and an older archive placed under a newer name. Only the intact one may proceed.

**Acceptance Scenarios**:

1. **Given** an intact scheduled archive, **When** it is restored, **Then** it is shown as verified and the restore proceeds.
2. **Given** a scheduled archive in which any file was changed, added, removed or duplicated, **When** it is restored, **Then** the restore stops with "This archive was changed after it was created" and nothing is written.
3. **Given** a scheduled archive whose manifest or signature was removed, **When** it is restored from its destination, **Then** it is treated as changed, not as an archive made elsewhere.
4. **Given** an uploaded zip from Settings → Export → JSON, **When** it is selected, **Then** the dialog marks it "Created outside Scheduled Backups", says that it cannot be verified, and asks for confirmation before restoring.

---

### User Story 5 - Teams run their own backups (Priority: P2)

A practice head connects the group's own bucket and schedules backups of the collections they manage. A colleague who manages one of those collections can look after the schedule during an absence.

**Why this priority**: Without delegation, IT becomes the bottleneck in large workspaces. Without limits, delegation would become a way to read other teams' collections.

**Independent Test**: With two managers whose collections overlap in one schedule, try each edit as each person, and confirm that neither can obtain content from a collection they do not manage.

**Acceptance Scenarios**:

1. **Given** the manager setting is on, **When** a collection manager creates a schedule, **Then** they can select only collections they manage, and cannot select the whole workspace.
2. **Given** Tom manages one of a schedule's two collections, **When** he edits it, **Then** he can change its name, timing and retention, pause, resume, run or delete it, and add another collection he manages.
3. **Given** the same schedule, **When** Tom tries to change its destination or prefix, or add a collection he can read but does not manage, **Then** the change is refused with an explanation.
4. **Given** a shared company destination, **When** a manager browses its archives, **Then** they see only archives containing a collection they manage, and can restore only those collections from them.
5. **Given** an admin turns the manager setting off, **When** a non-admin manager opens or calls any backup function, **Then** it is unavailable, and existing schedules keep running.
6. **Given** a collection manager who added their own destination leaves the workspace, **When** a schedule using it is next due, **Then** nothing is sent there until an authorized person confirms or replaces the destination, and those people are notified.

---

### User Story 6 - Restore as a new collection (Priority: P3)

A person restores an archive, from a destination or an upload, as a separate collection to compare or recover content without touching the current pages.

**Why this priority**: It is useful and low-risk, but close to today's import and does not solve broken links.

**Independent Test**: Restore an archive as new and confirm that the new collection is private to the restorer and the original is unchanged.

**Acceptance Scenarios**:

1. **Given** a member who may create collections and a valid export zip, **When** they restore it as new, **Then** a new private collection is created with new page ids and the member as its manager.
2. **Given** a shared archive containing collections the member does not manage, **When** they restore from the destination, **Then** those collections are neither offered nor restored.

---

### User Story 7 - See when a collection was last backed up (Priority: P3)

Anyone reading a collection sees on its Overview tab when it was last backed up.

**Why this priority**: It gives reassurance but does not affect whether backups work.

**Independent Test**: Complete a run and view the Overview as a member, viewer and guest with access to the collection.

**Acceptance Scenarios**:

1. **Given** a collection in a successful run three hours ago, **When** any person who can read it opens Overview, **Then** they see "Last backed up 3 hours ago" and no schedule, destination or error details.

### Edge Cases

- **Name resolution changes**: an endpoint that resolved to a public address when saved later resolves to a private one. The address is checked on every connection, so the run fails without contacting it.
- **Check file left behind**: the delete step of Check connection fails. The result says that `outline-check.txt` remains and must be removed by hand.
- **Overlapping folders**: two schedules would resolve to the same folder, or one inside the other. Saving is refused.
- **Retention cannot delete**: the bucket forbids deletion, for example through object lock. The run is still Complete, with a warning in its history.
- **Destination or prefix changed**: earlier archives stay where they are and are no longer removed by retention. The UI says so when saving.
- **Interrupted run**: a worker restart leaves no run stuck in progress and no partial archive that appears restorable.
- **Missed runs**: after downtime, an overdue schedule runs once, not once for every missed time.
- **Clock changes**: a daily or weekly schedule runs exactly once on days when clocks change.
- **Collection deleted from a schedule's scope**: remaining collections are backed up and the history names the omission, subject to FR-027.
- **Archive larger than the cap**: the run fails with the limit and the size reached, and uploads nothing restorable.
- **Attachments excluded or missing**: pages are restored, and the summary counts attachments that could not be restored.
- **Page open while restored**: collaborators see the restored version, and their open editors do not overwrite it.
- **Page's parent not restored**: the page is placed at the nearest restored ancestor, or at the top of the collection.
- **Original URL now used by another page**: the restored page gets a new URL, the other page is untouched, and the summary says so.
- **Two restores into one collection**: the second is refused while the first is running.
- **Server signing secret replaced or instance rebuilt with another secret**: earlier scheduled archives no longer verify and are refused. The operator documentation states that the secret must be retained.

## Requirements *(mandatory)*

### Functional Requirements

#### Destinations

- **FR-001**: A destination MUST have a name, provider (Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage, MinIO, Other S3-compatible), endpoint, region, bucket, optional prefix, path-style switch, access key id and secret access key.
- **FR-002**: Choosing a provider MUST only pre-fill the endpoint and path style. Any S3-compatible service at a permitted address MUST be usable.
- **FR-003**: Outline MUST refuse to connect to private, loopback, link-local and other non-public addresses. On self-hosted instances the operator MUST be able to allow specific private addresses through the instance's existing private-address allowlist. Link-local addresses, including cloud metadata services, MUST never be allowed. Outline cloud MUST NOT allow any private address. **(changed from PRD)**
- **FR-004**: The address rule in FR-003 MUST apply to the address actually connected to, on every connection for checks, backups, retention, listing and restores, and MUST also hold for redirects and when a proxy is used.
- **FR-005**: Plain `http` endpoints MUST be permitted on self-hosted instances, with a visible warning that content is sent unencrypted. Outline cloud MUST require `https` with a valid certificate. **(changed from PRD)**
- **FR-006**: Check connection MUST write `outline-check.txt` under the prefix, list the prefix, read the file back and delete it, with a separate result per step and a limit of 20 seconds per step. It MUST work with saved and unsaved settings.
- **FR-007**: When a storage operation fails, Outline MUST show the HTTP status and the error code and message from a recognized storage error response, as plain text with a bounded length. For any other response it MUST show the status and content type and say that the reply did not come from an S3-compatible service, without returning the body. The same rule MUST apply to run history, notifications and logs. **(changed from PRD)**
- **FR-008**: Leaving both key fields empty MUST use the server's own AWS identity only when all of the following hold; otherwise keys are required. **(changed from PRD)**
  - The instance is self-hosted and its operator has explicitly enabled server credentials for backups (off by default).
  - The person creating or editing the destination is an admin.
  - The endpoint is an Amazon S3 endpoint.
- **FR-009**: Supplying only one of the two key fields MUST be rejected. A failed or missing customer key MUST never cause a fallback to the server's identity.
- **FR-010**: Outline MUST refuse any destination that points at the bucket Outline uses for its own file storage.
- **FR-011**: Secret access keys MUST be encrypted at rest and MUST NOT be returned by any API response, event, log, error or notification, to anyone. **(changed from PRD)**
- **FR-012**: Reading a destination through the API MUST return every non-secret setting, whether a secret is saved, and when the secret last changed, so that external tooling can detect drift. The full access key id MUST be returned only to people who may edit the destination; others, and the web UI, get its last four characters.
- **FR-013**: When editing a destination, an empty secret field MUST keep the saved secret, except that a change to the endpoint, bucket or access key id MUST require the secret to be entered again. A check using changed settings MUST follow the same rule and never combine a saved secret with a new endpoint, bucket or access key id. **(changed from PRD)**
- **FR-014**: Destinations MUST belong to the workspace. Everyone who can set up backups MUST be able to see them, with the name of the person who added each, and use them for their own schedules.
- **FR-015**: Admins, and the person who added a destination while they can still set up backups, MUST be able to edit or delete it. A non-admin MUST NOT change its endpoint, bucket or prefix while any schedule using it contains a collection they do not manage. **(changed from PRD)**
- **FR-016**: A destination MUST NOT be deletable while any schedule uses it.
- **FR-017**: When the person who added a destination as a non-admin leaves, is suspended, or stops managing a collection being sent there, schedules sending affected collections to it MUST be held. They MUST resume once an admin, or someone who manages every collection in the schedule, confirms or replaces the destination. Admins and the remaining managers MUST be notified immediately, and held runs MUST appear in the history. When the person was an admin, schedules MUST continue and the remaining admins MUST be notified to review the destination. **(changed from PRD)**

#### Schedules

- **FR-018**: A schedule MUST have a name, a scope, a destination, an optional prefix, a frequency (hourly, daily at a time, weekly on a day at a time), a retention count from 1 to 365, and an Include attachments switch that is on by default.
- **FR-019**: Scope MUST be an explicit choice between "Selected collections" (at least one) and "Whole workspace". An empty selection MUST NOT mean the whole workspace. **(changed from PRD)**
- **FR-020**: Only admins MUST be able to create a whole-workspace schedule, change a schedule to that scope, or edit such a schedule. It MUST cover all active collections, including private ones, but no personal collections. Personal collections MUST NOT be selectable in any schedule.
- **FR-021**: Non-admins MUST only be able to create schedules for collections they manage, and MUST only be able to add collections they manage to an existing schedule. Pickers and the server MUST apply the same rule. **(changed from PRD)**
- **FR-022**: Anyone who can set up backups and manages at least one of a schedule's collections MUST be able to rename it, change its timing, retention and attachment setting, pause, resume, run or delete it, and add or remove collections they manage. Changing its destination or prefix MUST require managing every collection in the schedule, or being an admin. **(changed from PRD)**
- **FR-023**: A person viewing a schedule or its history MUST see the names only of collections they can read; others MUST be shown only as a count.
- **FR-024**: Schedules MUST belong to the workspace and continue when their creator leaves, is suspended or loses access, subject to FR-017.
- **FR-025**: Times MUST be interpreted in a workspace backup time zone, set by admins in Settings → Backups and shown beside every schedule time.
- **FR-026**: Due schedules MUST start within 10 minutes of their scheduled time under normal operation. A schedule MUST have at most one run in progress, whether scheduled or manual.
- **FR-027**: Each run MUST back up the full published page tree of the collections in scope as it is at run time, independent of any one person's access. A selected collection that no longer exists MUST be omitted and noted in the history; if none remain, the run MUST fail.
- **FR-028**: After a successful run, archives beyond the retention count MUST be deleted, oldest first. Only archives Outline has recorded as written by that schedule at that destination may be deleted. A failed run MUST NOT trigger deletion.
- **FR-029**: Each schedule MUST have its own folder, which MUST NOT equal, contain or sit inside another schedule's folder in the same bucket within the workspace. Prefixes MUST NOT be able to escape the destination's prefix.
- **FR-030**: Deleting a schedule MUST leave its archives in the customer's bucket, and the confirmation MUST say so.
- **FR-031**: Run history MUST show start time, duration, archive path, size, who started it, and outcome (Complete, Failed with the reason, Skipped because paused or held) and be kept for 90 days.
- **FR-032**: Three consecutive failures MUST notify admins, and the creator if they are still active and can see the schedule, by email and in the app, once per streak of failures and respecting notification preferences.
- **FR-033**: A run whose archive would exceed the configured maximum size (default 20 GB, set by the operator) MUST fail with a clear message.

#### Archives

- **FR-034**: Archives MUST be zip files in the JSON export format Outline ships at the time of release, and remain importable by the existing JSON import.
- **FR-035**: The archive path MUST be `<destination prefix>/<schedule prefix or schedule slug>/<UTC timestamp>.zip`.
- **FR-036**: Each archive MUST include `manifest.json`, listing the workspace, schedule, run time, and the path and SHA-256 of every other file except the signature, and `manifest.sig`, an HMAC-SHA256 signature made with a key specific to the workspace and to backup signing. The key MUST never leave the server.
- **FR-037**: Archives MUST NOT contain members' email addresses, credentials or destination settings.
- **FR-038**: Outline MUST record which collections each archive contains, and keep that record for as long as the archive is retained, even after its run history expires.
- **FR-039**: Backup content MUST NOT be written to Outline's own file storage. Temporary working copies MUST be deleted when a run or restore ends, whether or not it succeeds.

#### Restore

- **FR-040**: Restore from backup MUST list a chosen destination's archives, newest first, with schedule name, size and time, and MUST offer Upload an archive.
- **FR-041**: Admins MUST see all archives under the destination's prefix. Others MUST see only archives Outline recorded as containing at least one collection they currently manage, and MUST only be able to view and restore those collections. Archives without a record MUST be visible to admins only. The server MUST enforce this for listing and for restoring by path. **(changed from PRD)**
- **FR-042**: A restore MUST only read archives inside the chosen destination's prefix and belonging to the same workspace, or an upload made by the person restoring. Uploads MUST be deleted when the restore ends or after 24 hours if unused.
- **FR-043**: Restore as new collection MUST be available to admins and to members who can create collections, subject to FR-041. It MUST create new page ids, and the collection MUST be private with the restorer as manager, whatever access the archive records.
- **FR-044**: Restore in place MUST be available only to admins and managers of the target collection. The target MUST default to the archived collection when it still exists, and MUST NOT be a personal collection. When an archive holds several collections, the person MUST choose which one to restore.
- **FR-045**: Permissions MUST be checked when a restore is requested and again when it starts processing.
- **FR-046**: In-place restore MUST match pages by id only within the workspace. It MUST change a matched page only if the page is, or was when deleted, in the target collection or in another collection the restorer manages. Pages in personal collections, private drafts and pages in collections the restorer does not manage MUST be skipped, for admins as well where they have no access. **(changed from PRD)**
- **FR-047**: For each page it may change, in-place restore MUST:
  - update an existing page to its archived title, content and position, keeping the previous version in history;
  - bring back a deleted page with its original id and URL;
  - create a page that no longer exists with its original id and URL.
- **FR-048**: If an archived id or URL is in use outside the workspace, or the URL is in use by another page, the page MUST be created with a new one, links among the restored pages MUST be adjusted, and the summary MUST say that the original address could not be kept without saying who uses it. **(changed from PRD)**
- **FR-049**: Pages created after the archive was made MUST keep their content and remain reachable in the collection, including those nested under a restored page. The collection's name, access settings and members MUST NOT be changed by an in-place restore.
- **FR-050**: An archived attachment MUST be reused only if an attachment with that id exists in the same workspace and its file is available. Reuse MUST NOT remove it from, or change its link to, any other page. Otherwise it MUST be uploaded from the archive as a new attachment and references updated. **(changed from PRD)**
- **FR-051**: Before anything is written, Outline MUST verify the signature, that the workspace, schedule and run time match its record of the archive where one exists, and that the archive's files match the manifest exactly, with none changed, missing, added or duplicated. Any mismatch MUST stop the restore with "This archive was changed after it was created". The verified copy MUST be the copy that is restored.
- **FR-052**: An archive that Outline recorded writing, or that sits in a schedule's folder, MUST be refused if its manifest or signature is missing. **(changed from PRD)**
- **FR-053**: Any other archive without a manifest MUST be marked "Created outside Scheduled Backups" with a warning that its contents cannot be verified, and MUST require explicit confirmation. All permission rules MUST still apply.
- **FR-054**: Archive contents MUST be treated as untrusted even when verified: content MUST pass the same validation as other imports, and entry count, compressed size and total expanded size MUST be limited while reading. The limits MUST accept any archive that Outline can itself create under the configured maximum.
- **FR-055**: Original authorship MUST be kept only for verified archives and only for authors in the same workspace. Otherwise restored content MUST be attributed to the restorer.
- **FR-056**: Restore MUST run in the background, show pages and attachments restored so far, and finish with a link to the collection and a summary of what was restored, created, skipped and failed. A retried restore MUST NOT create duplicates.
- **FR-057**: Only one in-place restore per target collection MUST run at a time.
- **FR-058**: Restored pages MUST reach collaborators and search in the same way as other edits.

#### Administration and availability

- **FR-059**: Settings → Backups MUST let admins turn on **Enable scheduled backups**, set **Collection managers can set up backups** (on by default) and set the backup time zone. Turning backups off MUST stop new runs and restores but keep configuration and archives.
- **FR-060**: Turning the manager setting off MUST immediately remove all backup functions, including restore, from non-admins, while existing schedules keep running.
- **FR-061**: Every permission MUST be enforced by the server for the web UI and the API alike. All lookups MUST be limited to the caller's workspace, and an inaccessible item MUST be indistinguishable from one that does not exist.
- **FR-062**: The API MUST offer listing, reading, creating, updating and deleting destinations and schedules; checking a destination; running, pausing and resuming a schedule; and listing and restoring archives.
- **FR-063**: Check connection, Run now, archive listing and restore MUST be rate limited.
- **FR-064**: On Outline cloud, backups MUST be limited to enabled beta workspaces before general availability and to Business and Enterprise plans afterwards, with hourly schedules on Enterprise only. Losing the plan MUST pause affected schedules and notify admins, not delete them. On self-hosted instances backups MUST be available by default, and the operator MUST be able to disable them.
- **FR-065**: Creating, changing, deleting, running, pausing, resuming and confirming destinations and schedules, and requesting restores, MUST be recorded in the audit log with the actor, IP address and names of changed fields. Secret values MUST NOT be recorded.
- **FR-066**: Outline MUST measure runs by outcome, run duration, archive size, restore duration and failed connection checks by provider.
- **FR-067**: Collection Overview MUST show the time of the last successful backup, and nothing else about backups, to everyone who can read the collection.
- **FR-068**: Deleting a workspace MUST stop its schedules and delete its destinations and saved keys. Archives in customer storage are not touched.

### Key Entities

- **Backup destination**: A connection to a customer's bucket. Belongs to one workspace; records who added it, its connection settings, its protected secret and when that last changed, its last check result, and whether it needs confirmation.
- **Backup schedule**: What to back up, where, when and how many archives to keep. Belongs to one workspace, uses one destination, and has an explicit scope. Records its creator, paused or held state, and last run.
- **Backup run**: One backup or restore attempt, with its schedule if any, who started it, timing, outcome, reason for failure, size, verification result and progress. Kept for 90 days.
- **Archive record**: Outline's record of an archive it wrote: destination, path, schedule, run time and collections contained. Governs retention, who may see the archive, and whether a manifest is required. Outlives the backup run.
- **Archive**: The zip file in customer storage, holding exported collections, attachments, and a signed manifest.
- **Workspace backup settings**: Whether backups are enabled, whether collection managers can set them up, and the backup time zone.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 95% of scheduled runs complete successfully, with a median duration under 3 minutes for workspaces under 5 GB.
- **SC-002**: A person with bucket details ready can connect storage and create a first schedule in under 5 minutes.
- **SC-003**: After an in-place restore, 100% of pages the restorer may change, and whose original addresses are free, open at their original URLs, and links, mentions, stars and pins to them work.
- **SC-004**: 100% of pages created after the archive was made are unchanged and reachable after an in-place restore.
- **SC-005**: In permission tests covering every backup function and role, no one obtains or changes content of a collection they do not manage, or of another workspace.
- **SC-006**: In tests covering every type of alteration in FR-051 and FR-052, 100% of altered archives are refused with nothing written.
- **SC-007**: No secret access key appears in any response, log, event or notification, and no connection reaches an address that is not permitted.
- **SC-008**: 20% of Business and Enterprise workspaces have an active schedule 60 days after general availability, and 30% of self-hosted instances reporting telemetry do within 90 days.
- **SC-009**: Support tickets tagged `restore` that mention broken links fall to zero in the two quarters after general availability.

## Assumptions

### Changes from the PRD and why

- **Private addresses (FR-003, FR-004; PRD FR-2, G5, §8.2)**: The PRD wants any endpoint reachable with no extra setup, on cloud and self-hosted. Any collection manager could then use Outline's servers to reach internal services. Outline already blocks private addresses unless the operator allows them, so backups follow that rule. Corvid's operator must allow the MinIO address once. Outline cloud has no route to a customer's private network, so G5 is met there only for publicly reachable storage.
- **Plain `http` (FR-005; PRD FR-2)**: The PRD's reason is on-premise storage on an internal network, which does not apply to cloud, where backups would cross the internet unencrypted.
- **Provider errors (FR-007; PRD FR-3)**: Returning any response body as-is would let someone read pages from whatever server they point Outline at. The code and message carry the diagnosis the PRD cites ("SignatureDoesNotMatch", "AccessDenied"). A proxy page is identified as not being a storage response.
- **Server credentials (FR-008 to FR-010; PRD FR-4)**: On cloud, the server's identity is Outline's own, so any customer could act with Outline's access to storage. This contradicts goal G4. On self-hosted instances the identity belongs to the operator, who may not be the workspace admin, so the operator opts in.
- **Halden's hosting is unclear**: The PRD appendix lists Halden as a cloud customer, but the quotes and Flow A describe self-hosting on EC2. This specification follows the quotes. If Halden is on cloud, it needs access keys in this release; keyless access through a role in the customer's account, protected by a workspace-specific identifier, would be a separate addition. **Product should confirm this before the beta.**
- **Keys in API responses (FR-011, FR-012; PRD §10)**: The PRD returns stored keys to everyone who can set up backups. Drift detection needs the settings and a sign that the secret changed, not the secret.
- **Re-entering the secret (FR-013; PRD FR-6)**: Re-entry on a new endpoint, bucket or key id prevents a saved key from being used somewhere its owner did not intend. Prefix changes still need no key, but endpoint changes now do.
- **Editing shared schedules and destinations (FR-015, FR-021, FR-022; PRD FR-11, §11)**: Under the PRD, a manager of one collection could redirect a shared schedule to their own bucket, or add any collection they can see, and so receive content they may not export. This contradicts goal G3. Flow C still works: Tom can move the schedule to Sunday, and can add Litigation Precedents provided he manages it.
- **Holding after departure (FR-017; PRD FR-10)**: Schedules still survive their creator. The exception covers a destination added by a non-admin who has left or lost access, who may still control the bucket and would keep receiving private content.
- **Explicit scope (FR-019; PRD FR-9, §9)**: Treating an empty list as the whole workspace means that removing the last collection could silently export everything.
- **Archive visibility (FR-041; PRD FR-5, FR-19, §10)**: Sharing a destination would otherwise let any manager restore another team's archive as a new collection and read it. Limiting by collection keeps shared buckets and shared schedules usable.
- **Page and attachment matching (FR-046, FR-048, FR-050; PRD FR-21, FR-22, §8.4)**: Ids are unique across the instance, so an id alone does not show that the restorer may change the page. A crafted archive could otherwise overwrite or take pages from other collections or workspaces.
- **Missing manifests (FR-052; PRD FR-24)**: Accepting every archive without a manifest would let someone bypass verification by deleting the manifest. Manual and older exports remain restorable.

### Decisions on open questions and gaps

- PRD open questions: personal collections are excluded with no opt-in; SFTP and tiered retention are out of scope; "Last backed up" is visible to everyone who can read the collection, as PRD §5 describes.
- Outline has no workspace time zone today, only one per user. The new backup time zone defaults to UTC.
- The PRD says that the JSON export is `exportVersion` 2, but this repository writes version 1. Version 1 already carries the page ids, URL ids and attachment ids needed, so no version change is assumed.
- Existing JSON import is admin-only. Allowing members who can create collections to restore as new is a deliberate extension from the PRD, limited by FR-043, FR-054 and FR-055.
- Drafts, comments, revision history, stars and pins are not in the JSON export and are not backed up. Existing stars and pins work again because the page id is unchanged; records already purged with a permanently deleted page cannot be recovered.
- The default 20 GB cap is below Nordlicht's 40 GB archives. Its operator must raise the cap, and existing import size limits must not apply to backup restores.
- An archive that fails verification has no override, including for admins, as the PRD specifies. Self-hosted operators must keep the server's `SECRET_KEY` to restore after rebuilding an instance.
- Bucket-side access is the customer's responsibility: anyone who can read the bucket can read the archives. The destination form says so.

### Scope and dependencies

- Out of scope: incremental backups, storage that is not S3-compatible, encryption by Outline before upload, restoring single paragraphs or revisions, and the Terraform provider itself.
- The feature depends on the existing JSON export and import, background workers and scheduled jobs, private-address filtering, notifications, audit log, and plan entitlements. The existing export is run for a specific user; backups need it to work without borrowing any person's access.
- Workers need temporary disk space for the largest permitted archive.
- Delivery follows the PRD milestones: destinations 11 January 2027, cloud and self-hosted beta 1 February, in-place restore 1 March, feature freeze 26 March, general availability 20 April 2027 in 1.16.
