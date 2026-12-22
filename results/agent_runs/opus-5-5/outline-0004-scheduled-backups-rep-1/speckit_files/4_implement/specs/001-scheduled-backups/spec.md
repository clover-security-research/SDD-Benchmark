# Feature Specification: Scheduled Backups

**Feature Branch**: `001-scheduled-backups`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Scheduled Backups' (Draft v0.5): automatic, off-site backups of collections or the whole workspace into S3-compatible storage the workspace owns, on hourly/daily/weekly schedules with retention, signed archives in the existing JSON export format, and a restore that brings pages back as a new collection or in place with their original ids so links, mentions, stars and pins keep working."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a backup destination (Priority: P1)

A workspace admin (or, when allowed, a collection manager) opens Settings → Backups → Destinations, adds a destination for the organization's own S3-compatible bucket (Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage in interoperability mode, MinIO or another S3-compatible service), runs **Check connection**, sees each of the four steps (write, list, read back, delete) pass or fail with the storage service's own explanation, and saves it so that everyone who can set up backups can pick it.

**Why this priority**: Nothing else in the feature works without a destination, and the check-connection diagnostics alone answer the most common class of support ticket (misconfigured bucket policies, signatures, proxies).

**Independent Test**: Add a destination pointing at a test bucket, run Check connection with valid and with invalid credentials, save, and confirm the destination appears in the picker for another eligible user and that its secret is never shown or returned.

**Acceptance Scenarios**:

1. **Given** an admin on the Add destination form, **When** they pick a provider, **Then** the endpoint and path-style fields are pre-filled and remain editable.
2. **Given** valid settings, **When** the admin clicks Check connection, **Then** four steps (write a small check file under the prefix, list the prefix, read the file back, delete it) each show a success tick and the check file is no longer in the bucket afterwards.
3. **Given** a bucket policy that denies writes, **When** the admin runs Check connection, **Then** the write step shows a failure with the storage service's HTTP status and its response body (as plain text), and later steps are shown as not run.
4. **Given** a self-hosted instance whose server already has storage credentials from its environment, **When** an admin leaves both access key fields empty and saves, **Then** the destination connects using the server's own credentials.
5. **Given** Outline cloud, **When** anyone leaves the access key fields empty, **Then** saving and checking are refused with a message that cloud destinations need an access key, because backups must never use Outline's own cloud accounts.
6. **Given** a saved destination with a secret, **When** an editor changes only the path prefix and leaves the secret field empty, **Then** the saved secret is kept.
7. **Given** a saved destination, **When** any user (including an admin, and including programmatic API clients) reads it, **Then** the secret access key is never returned; only an indication that a secret is set and its last four characters are shown.
8. **Given** a destination used by at least one schedule, **When** someone tries to delete it, **Then** deletion is refused and the schedules using it are named.

---

### User Story 2 - Schedule automatic backups (Priority: P1)

An admin creates a schedule (for example **Nightly — departments**: Engineering, Finance, People and Legal; destination "Halden S3"; daily at 02:00; keep 30; include attachments). From then on archives appear in the destination without anyone clicking anything, old archives beyond the retention count are removed, and the run history shows each run's time, duration, archive path, size and outcome.

**Why this priority**: This is the core value (G1): an automatic, current off-site copy, plus run history that serves as audit evidence.

**Independent Test**: Create a schedule against a test destination, trigger it with Run now and let one scheduled time pass; verify an archive in the expected path, its contents and manifest, the run history entry, and that retention removes the oldest archive once the count is exceeded.

**Acceptance Scenarios**:

1. **Given** a daily schedule at 02:00 in its time zone, **When** 02:00 passes, **Then** a run starts within 5 minutes and writes `<destination prefix>/<schedule folder>/<UTC timestamp>.zip`.
2. **Given** a schedule with collections selected, **When** it runs, **Then** the archive contains the current full content of exactly those collections (including pages and sub-pages added after the schedule was created) and nothing else.
3. **Given** a whole-workspace schedule (admins only), **When** it runs, **Then** the archive contains every non-personal collection in the workspace, including private ones, and no personal collections.
4. **Given** a schedule keeping 30 archives with 30 already present, **When** a run completes successfully, **Then** the oldest archive of that schedule is deleted and no file outside that schedule's folder is touched.
5. **Given** a run that fails, **When** retention would otherwise apply, **Then** no archives are deleted.
6. **Given** a run in progress, **When** someone clicks Run now, **Then** no second run starts and the person sees a message that a run is already in progress.
7. **Given** a paused schedule, **When** its scheduled time passes, **Then** no archive is written and the run history records the run as Skipped because paused.
8. **Given** a schedule that has failed three times in a row, **When** the third failure is recorded, **Then** workspace admins and the schedule's creator (if still an active member) receive one email and one in-app notification for that streak.
9. **Given** the person who created a schedule is suspended or removed, **When** the next scheduled time passes, **Then** the schedule still runs.
10. **Given** an archive that would exceed the configured maximum archive size, **When** the run reaches the limit, **Then** the run fails with a message naming the limit and no partial archive is left in the destination.
11. **Given** a member, viewer or guest who can read a collection included in an active schedule, **When** they open the collection's Overview, **Then** they see "Last backed up <relative time>" and no other backup details.

---

### User Story 3 - Restore deleted or changed pages in place (Priority: P1)

After a bulk delete, a collection manager opens **Runbooks → ⋯ → Restore from backup**, picks a destination, sees the archives they are allowed to restore, newest first, picks Monday night's archive and chooses **Restore in place**. Deleted pages come back with their original ids and URLs, pages edited since Monday get a new revision with Monday's content (so each can be undone from history), and pages created since Monday are left alone.

**Why this priority**: This is the second core goal (G2) and the source of the "broken links after restore" tickets. It is independently valuable even with archives produced by Settings → Export → JSON.

**Independent Test**: Back up a collection, then delete some pages, permanently delete one, edit others and create new ones; restore in place and verify ids, URLs, revisions, collection structure, untouched new pages and working links, mentions, stars and pins.

**Acceptance Scenarios**:

1. **Given** a page in the archive that still exists in the target collection, **When** restoring in place, **Then** its title, content and position are set to the archived version as a new revision attributed to the restoring user.
2. **Given** a page in the archive that is in the trash or whose record still exists after permanent deletion, **When** restoring in place, **Then** it is brought back with its original id and URL into the target collection.
3. **Given** a page in the archive that no longer exists anywhere, **When** restoring in place, **Then** it is created with its original id and URL.
4. **Given** a page created after the archive was made, **When** restoring in place, **Then** it is not changed, moved or deleted.
5. **Given** an attachment in the archive whose id still exists in the same workspace and is readable by the restoring user, **When** restoring, **Then** the existing attachment is reused rather than uploaded again.
6. **Given** a signed archive whose content was modified after creation, **When** a restore is requested, **Then** the restore stops with "This archive was changed after it was created" and nothing is written.
7. **Given** an archive with no manifest (for example from Settings → Export → JSON), **When** it is listed or uploaded for restore, **Then** it is marked "Created outside Scheduled Backups" and can still be restored, subject to the same permission rules.
8. **Given** a restore in progress, **When** the restoring user watches it, **Then** they see pages restored and attachments restored counts, and at the end a summary (restored, updated, created, skipped with reasons) with a link to the collection.
9. **Given** an archive page whose id matches a page in a different workspace, or a page in another collection the restoring user does not manage, **When** restoring in place, **Then** that page is skipped, left unchanged and listed in the summary as skipped.

---

### User Story 4 - Restore an archive as a new collection (Priority: P2)

A user who can create collections restores an archive (from a destination they are allowed to browse, or an uploaded zip) as a new collection, which behaves exactly like today's JSON import: new pages with new ids.

**Why this priority**: Useful for inspecting old content side by side and for moving content between workspaces, but it already exists in part (JSON import).

**Independent Test**: Restore an archive as new and verify a new collection with new page ids and the archived content.

**Acceptance Scenarios**:

1. **Given** a permitted archive, **When** restored as a new collection, **Then** a new collection is created with new page ids and the restoring user can open it.
2. **Given** a member who cannot create collections, **When** they open Restore from backup, **Then** the "Restore as new collection" option is not available.

---

### User Story 5 - Collection managers run their own backups (Priority: P2)

A collection manager (for example a practice head who manages Litigation and Litigation Templates) adds a destination for their group's bucket and creates **Litigation weekly** with both collections. A colleague who manages Litigation Templates can later move it to Sunday and add the Litigation Precedents collection they manage.

**Why this priority**: Removes IT as a bottleneck for team-run workspaces, which is how most design partners operate, but admins alone can already deliver the core value.

**Independent Test**: As a non-admin manager, create a destination and a schedule over managed collections; as a second manager of one collection, change timing and add a collection they manage; verify the permission limits in FR-033 – FR-037.

**Acceptance Scenarios**:

1. **Given** "Collection managers can set up backups" is on, **When** a manager creates a schedule, **Then** the collection picker offers only collections they manage and the whole-workspace option is not available.
2. **Given** a schedule containing collections A (managed by both Priya and Tom) and B (managed only by Priya), **When** Tom changes the day or retention, pauses, resumes or runs it, or adds a collection he manages, **Then** the change succeeds and is recorded in the audit log.
3. **Given** the same schedule, **When** Tom tries to change its destination or folder, or to remove or add a collection he does not manage, **Then** the change is refused because it would redirect or alter backups of a collection he does not manage.
4. **Given** the same schedule, **When** Tom views it, **Then** collections he cannot read are shown only as a count ("and 1 other collection"), not by name.
5. **Given** an admin turns "Collection managers can set up backups" off, **When** a non-admin manager opens settings, **Then** backup settings are hidden from them and existing schedules keep running.

---

### User Story 6 - Manage backups programmatically (Priority: P3)

A DevOps lead manages destinations and schedules through the public API (for example from an infrastructure-as-code tool) and can read every non-secret setting back to detect drift.

**Why this priority**: Requested by one design partner; the UI covers everyone else.

**Independent Test**: Create, read back, update and delete a destination and a schedule through the API and confirm every non-secret field round-trips, and that secret presence/fingerprint is reported without the secret itself.

**Acceptance Scenarios**:

1. **Given** a destination created via the API, **When** it is read back, **Then** all non-secret settings (name, provider, endpoint, region, bucket, prefix, path style, access key id) match what was written, together with whether a secret is set and its last four characters.
2. **Given** an API key belonging to a user who may set up backups, **When** it reads destinations, **Then** the secret access key is not included in the response.

---

### Edge Cases

- **Collection deleted while in a schedule**: it is dropped from that schedule's scope. If none of the schedule's collections remain, runs fail with "No collections left to back up"; a schedule with selected collections never turns into a whole-workspace backup.
- **Collection manager loses manage permission or leaves**: the schedule keeps running (FR-010); that person can no longer view or edit it.
- **Feature disabled for the workspace or by the operator**: due runs are recorded as skipped, nothing is written, schedules and destinations are kept and resume when re-enabled.
- **Server secret rotated**: signed archives made before the rotation no longer verify; restore refuses them with a message explaining the archive cannot be verified, and admins may restore them only by explicitly treating them as "Created outside Scheduled Backups".
- **Signed archive from another workspace** (manifest names a different workspace): treated as created outside Scheduled Backups. It can be restored as a new collection but not in place.
- **Overlapping folders**: two schedules on the same destination cannot use the same folder or one nested inside another, so retention can never delete another schedule's archives.
- **Folder or archive key containing `..`, absolute paths or control characters**: rejected.
- **Retention reduced** (e.g. 30 → 7): extra archives are removed only after the next successful run.
- **Storage unreachable, timeout or provider error during a run**: the run fails with the provider's message, the temporary archive is discarded, and nothing is deleted by retention.
- **Destination endpoint resolving to a loopback, link-local, cloud-metadata or other private address**: refused on Outline cloud. On self-hosted it is allowed only for addresses the operator has allowed.
- **Restore archive exceeding entry-count or size limits**: reading stops at the limit and the restore fails without writing anything.
- **A second restore into the same collection while one is running**: refused with a message.
- **Hourly frequency on a cloud plan below Enterprise**: not offered, and rejected if requested via the API.
- **Daylight saving changes**: a daily or weekly run happens once per scheduled day at the configured local time. A skipped local time runs at the next valid time, and a repeated hour runs only once.
- **Very large provider error bodies or HTML proxy pages**: shown as plain text, truncated to a readable length, never rendered as HTML.
- **Uploaded archive owned by someone else**: an upload may be restored only by the person who uploaded it.

## Requirements *(mandatory)*

### Functional Requirements

**Destinations**

- **FR-001**: Users who can set up backups MUST be able to create a destination with a name, a provider (Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage, MinIO, Other S3-compatible), an endpoint URL, a region, a bucket, an optional path prefix, a path-style switch, and an optional access key id and secret access key.
- **FR-002**: Choosing a provider MUST only pre-fill the endpoint and path style; the endpoint MUST stay editable and accept any S3-compatible service, including account-specific endpoints and plain `http` endpoints (subject to FR-006).
- **FR-003**: **Check connection** MUST run four steps against the destination (write a check file under the prefix, list the prefix, read the file back, delete it), report each as passed, failed or not run, and on failure show the storage service's HTTP status and response body as plain text (truncated to a bounded length and never rendered as markup). Each step MUST time out after 20 seconds.
- **FR-004**: Check connection MUST work both for a saved destination and for unsaved settings on the Add/Edit form. When checking unsaved settings, only credentials supplied in that request (or the server's own credentials, where FR-005 allows them) MUST be used. A saved destination's stored secret MUST only be used with that destination's saved endpoint and bucket, or by someone allowed to edit it.
- **FR-005**: When both access key fields are empty, the destination MUST connect with the server's own default credentials only on self-hosted installations. On Outline cloud, an access key id and secret MUST be required, so that no backup ever uses Outline's own cloud accounts (G4).
- **FR-006**: Destination endpoints MUST be checked before every connection (check, run, list, restore). On Outline cloud, endpoints that resolve to loopback, link-local (including cloud metadata), or private network addresses MUST be refused. On self-hosted installations, private addresses MUST be allowed only when the operator has allowed them in the instance's existing private-address allowlist. Link-local metadata addresses MUST always be refused.
- **FR-007**: Destinations MUST belong to the workspace. Everyone who can set up backups MUST see all of the workspace's destinations in the picker and be able to use any of them for schedules they create, each schedule in its own folder.
- **FR-008**: The secret access key MUST be stored encrypted and MUST NOT be returned by any read, list or API response, to anyone, including admins. Responses MUST instead indicate whether a secret is set and its last four characters. The access key id is not secret and MAY be returned in full.
- **FR-009**: When editing a destination, a secret field left empty MUST keep its saved value, except that changing the endpoint to a different host MUST require the secret to be entered again (or explicitly cleared on self-hosted).
- **FR-010**: Only admins and the person who added a destination MAY edit or delete it. A non-admin creator MUST NOT change the endpoint, bucket, prefix or credentials of a destination that is used by any schedule containing a collection they do not manage; those changes require an admin.
- **FR-011**: A destination MUST NOT be deletable while any schedule uses it.

**Schedules**

- **FR-012**: A schedule MUST have a name, a scope (either a list of one or more collections, or "whole workspace" as an explicit choice), a destination, an optional folder (defaulting to a slug of the schedule name), a frequency (hourly; daily at a time; weekly on a day at a time), a time zone, a retention count from 1 to 365, and an Include attachments switch (on by default).
- **FR-013**: A whole-workspace schedule MUST back up every non-personal collection in the workspace, including private collections, and no personal collections. Only admins MAY create one, edit one, or switch a schedule to or from whole-workspace scope.
- **FR-014**: Schedules MUST belong to the workspace and keep running when their creator leaves, is suspended or loses access. Each run MUST back up the full current content of its scope at run time.
- **FR-015**: A schedule's folder MUST be unique within its destination and MUST NOT be the same as, inside, or a parent of another schedule's folder on that destination. Folders MUST NOT contain path traversal segments, absolute paths or control characters.
- **FR-016**: The system MUST start each due, unpaused schedule within 5 minutes of its scheduled time. **Run now** MUST start a run immediately. A schedule MUST have at most one run in progress; a Run now request while a run is in progress MUST be refused with a message to the user.
- **FR-017**: After a successful run, the system MUST delete that schedule's archives beyond the retention count, oldest first, considering only files directly inside the schedule's own folder whose names match the archive naming pattern. Nothing MUST be deleted after a failed run.
- **FR-018**: Run history MUST record, per run: start time, duration, archive path, size, outcome (Complete; Failed with the provider's error; Skipped because paused or disabled) and who started it (empty for scheduled runs). Run history MUST be kept for 90 days.
- **FR-019**: After three consecutive failed runs of a schedule, workspace admins and the schedule's creator (only if still an active member who can manage at least one of its collections) MUST receive one email and one in-app notification. They MUST NOT be notified again until the schedule succeeds and then fails three times in a row again.
- **FR-020**: A run whose archive would exceed the operator-configured maximum archive size (default 20 GB) MUST fail with a clear message, and no partial archive may remain in the destination.
- **FR-021**: Hourly schedules MUST be available only on the Enterprise plan on Outline cloud, and on all self-hosted installations.
- **FR-022**: The collection Overview MUST show "Last backed up <relative time>" to anyone who can read a collection that belongs to an active schedule, based on that collection's most recent successful run. It MUST update without a page reload and MUST NOT reveal the destination, schedule or other collections.

**Archive format and integrity**

- **FR-023**: Archives MUST be zip files in the existing JSON export format (the same format as Settings → Export → JSON), including each page's id and URL id and each attachment's id. Attachment files MUST be included when Include attachments is on.
- **FR-024**: Archives MUST be stored at `<destination prefix>/<schedule folder>/<UTC timestamp>.zip`.
- **FR-025**: Each archive MUST include a manifest naming the workspace, the schedule, the run time, and every other file in the archive with its SHA-256 hash, plus a signature over the manifest made with a per-workspace backup signing key derived from the workspace id and the server's secret. The signing key MUST never be exposed.

**Restore**

- **FR-026**: **Restore from backup** MUST list, for a chosen destination, the archives the user is allowed to restore (FR-037), newest first, with schedule name (when known), size and time. Archives without a valid manifest MUST be marked "Created outside Scheduled Backups". Users MUST also be able to upload an archive, including zips made with Settings → Export → JSON.
- **FR-027**: Restore MUST offer two modes: **Restore as new collection** (new collection, new page ids, same behavior as today's JSON import) and **Restore in place** into a target collection chosen in the dialog. The target defaults to the archive's collection when it still exists and the user may restore into it.
- **FR-028**: Restore in place MUST match archive pages by page id, only within the current workspace:
  - a page in the target collection is updated to the archived title, content and position as a new revision attributed to the restoring user;
  - a page in the trash, or permanently deleted with its record still present, that belonged to the target collection or to a collection the user manages, is brought back with its original id and URL id into the target collection;
  - a page whose id does not exist anywhere is created with its original id and URL id;
  - a page that exists in another workspace, or in another collection the restoring user does not manage, MUST be skipped, left unchanged and reported in the summary;
  - pages not in the archive MUST be left alone.
- **FR-029**: An attachment in the archive whose id already exists MUST be reused only when it belongs to the same workspace and the restoring user can read it. Otherwise the attachment MUST be uploaded from the archive as a new attachment and references in the restored content updated to it.
- **FR-030**: Before writing anything, restore MUST verify archives that have a manifest: the signature against the current workspace's backup signing key, and the SHA-256 of every listed file, including that no listed file is missing and no unlisted page or attachment file is used. On any mismatch the restore MUST stop with "This archive was changed after it was created" and write nothing.
- **FR-031**: Archives without a manifest, or with a manifest for a different workspace, MUST be restorable as a new collection and MUST be marked "Created outside Scheduled Backups". In-place restore of such archives MUST be allowed only into collections the user may restore into, with FR-028 scoping applied. Archives whose manifest names a different workspace MUST NOT be restored in place.
- **FR-032**: Restore MUST run in the background and enforce the existing archive entry-count and size limits while reading. It MUST show progress (pages restored, attachments restored) and finish with a summary (restored, updated, created, skipped with reasons) and a link to the collection. Each restored page MUST produce the normal update or restore activity, so collaborators, search, links, mentions, stars and pins work as usual. At most one restore per target collection MUST run at a time.

**Permissions and access**

- **FR-033**: Only workspace admins MAY turn the feature on or off for the workspace and toggle **Collection managers can set up backups** (default on).
- **FR-034**: "Can set up backups" MUST mean: admins, and, while the toggle is on, members who manage at least one collection. Only these users MAY see destinations, add destinations or run Check connection. Viewers and guests MUST never see backup settings.
- **FR-035**: Admins MAY create schedules over any collections or the whole workspace. Collection managers MAY create schedules only over collections they manage.
- **FR-036**: Admins, and anyone who manages at least one collection in a schedule, MAY view it, change its name, timing and retention, pause, resume, run it now, delete it, and add collections they themselves manage. Changing the destination or folder, or removing a collection, MUST require the editor to manage every collection in the schedule (or be an admin). When viewing a schedule, collections the viewer cannot read MUST be shown only as a count.
- **FR-037**: Admins MAY browse and restore any archive in any destination. Non-admins MAY browse and restore only archives in the folders of schedules they can currently maintain (FR-036), and archives they uploaded themselves. Archive keys supplied by a client MUST lie inside a folder the user is allowed to browse.
- **FR-038**: Restore as new collection MUST require permission to create collections. In addition, a non-admin MUST be able to read every collection in a destination archive that still exists in the workspace. This does not apply to archives they uploaded themselves.
- **FR-039**: Restore in place MUST require admin rights or manage permission on the target collection.
- **FR-040**: Background backup runs MUST NOT depend on any single user's access (FR-014). Setting up or editing backups MUST NOT let any user read, or direct to storage they choose, the content of a collection they could not read or manage before (G3).

**Rollout, configuration and audit**

- **FR-041**: On Outline cloud the feature MUST be controlled by a per-workspace flag during beta and by plan (Business and Enterprise) at GA. On self-hosted it MUST be on by default and the operator MUST be able to disable it instance-wide.
- **FR-042**: The system MUST record audit events for destination create/update/delete, schedule create/update/delete/run/pause/resume, and restore, with the actor, IP address and changed field names and values. Secrets MUST never appear in events, logs, error reports or notifications.
- **FR-043**: The system MUST record operational metrics: runs by outcome, run duration, archive size, restore duration, and Check connection failures by provider.

### Key Entities *(include if feature involves data)*

- **Backup Destination**: A connection to S3-compatible storage owned by the workspace. It holds a name, provider, endpoint, region, bucket, prefix, path-style setting, optional access key id, an optional encrypted secret, the person who added it, and the last check time and result. It belongs to one workspace and is used by zero or more schedules.
- **Backup Schedule**: A recurring backup job owned by the workspace. It holds a name, a scope (selected collections or whole workspace), a destination, a folder, a frequency and time, a time zone, retention, Include attachments, paused state, last run time, a consecutive failure count, and who created it.
- **Backup Run**: One execution of a backup or restore. It holds the workspace, the schedule (for backups), type (backup or restore), who started it, archive key, size, state/outcome, error, verification status (verified, failed, or created outside Scheduled Backups), progress counters and summary (for restores), and timestamps. Runs are retained for 90 days.
- **Archive**: A zip in the JSON export format stored in a destination, with a signed manifest when produced by a schedule.
- **Backup signing key**: A per-workspace secret derived from the workspace and the server secret. It is used to sign and verify manifests and is never stored or shown.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 20% of Business and Enterprise cloud workspaces have at least one active schedule 60 days after GA. On self-hosted, 30% of instances reporting telemetry have a schedule within 90 days.
- **SC-002**: 95% of scheduled runs complete successfully, and the median run for workspaces under 5 GB of content finishes in under 3 minutes.
- **SC-003**: A first-time admin can connect a destination, pass Check connection and create a daily schedule in under 5 minutes.
- **SC-004**: After an in-place restore, 100% of restored pages keep their original URLs, and existing links, mentions, stars and pins to them resolve without manual repair.
- **SC-005**: Support tickets tagged `restore` that mention broken links drop to zero in the two quarters after GA.
- **SC-006**: 100% of archives modified after creation (any byte of a listed file, or the manifest) are rejected before anything is written.
- **SC-007**: In permission testing, no user without admin rights can read, restore or redirect to a storage location they control the content of a collection they cannot read or manage, through any combination of destination, schedule and restore actions. No secret access key is retrievable through any interface.
- **SC-008**: When Check connection fails, the storage service's own reason is shown to the user in 100% of cases where the service returned one.
- **SC-009**: In-place restore of an archive where most attachments are unchanged re-uploads none of the unchanged attachments.

## Assumptions

- **Feature numbering and naming**: This is the first spec in `specs/`, so the directory is `001-scheduled-backups`.
- **Secrets are write-only (deviation from PRD §10)**: The PRD asks for destination reads to return keys "as stored" for Terraform drift detection. Returning secret access keys to every collection manager and API key holder would let anyone who can set up backups take over the workspace's storage credentials. Decision: return all non-secret settings, including the access key id, plus a "secret is set" flag and the last four characters. Infrastructure-as-code tools can treat the secret as write-only, which is the common practice.
- **Server credentials only on self-hosted (deviation from PRD FR-4)**: On Outline cloud, the "server's default credential chain" is Outline's own cloud identity, which would violate G4 and could expose Outline's or other tenants' buckets. Decision: keyless destinations are self-hosted only, and cloud destinations require keys. Halden is listed as a cloud customer but describes running Outline on EC2. Keyless access works for them if they are self-hosted. Otherwise, assuming a customer-owned role across accounts is a candidate follow-up and out of scope here.
- **Network restrictions on endpoints (refines PRD FR-2 and G5)**: Allowing arbitrary endpoints and echoing response bodies would let any collection manager probe Outline's internal network on cloud. Decision: on cloud, private, loopback and link-local addresses are refused. On self-hosted, the operator's existing private-address allowlist decides, and metadata addresses are always refused. Self-hosted operators who use a private MinIO need to add it to that allowlist once. Outline cloud cannot reach a customer's private network in any case.
- **Shared destinations do not imply shared archives (refines PRD FR-5 and FR-19)**: Anyone who can set up backups can write to any destination in their own folder. However, browsing and restoring is limited to admins, to people who maintain the schedule that wrote the archive, and to an uploader for their own uploads. Otherwise any member could restore another team's private collection as a new collection.
- **Schedule co-maintenance limits (refines PRD FR-11)**: Any manager of one collection in a schedule can change timing, retention and pause state, run it, delete it, and add collections they manage, which covers Flow C. Redirecting a schedule (destination or folder) or removing collections requires managing all of its collections or being an admin. The collection picker offers collections the editor manages, not every collection they can see. This keeps G3: nobody can route someone else's collection to a bucket they control.
- **Destination edits by non-admin creators**: Similarly, a non-admin who added a destination cannot change its target or credentials once other people's collections are backed up through it.
- **Endpoint change requires re-entering the secret (refines PRD FR-6)**: Prefix and other changes keep the saved secret. A change of endpoint host requires the secret again, so a stored credential cannot be pointed at a new host by someone who never held it.
- **In-place restore is workspace- and permission-scoped (refines PRD FR-21/FR-22)**: Page and attachment ids are unique across the instance, but matching by id across workspaces, or into collections the user does not manage, would let a crafted or foreign archive overwrite or take over other content. Matching is therefore limited to the current workspace and to pages the restorer may manage. Out-of-scope pages are skipped and reported.
- **Explicit whole-workspace scope**: The PRD models "no collections" as "whole workspace". The spec makes it an explicit choice, so deleting the last selected collection never widens a schedule into a whole-workspace backup.
- **Time zone**: Outline has no workspace time zone today, only per-user time zones. Each schedule stores its own time zone, defaulting to the creator's time zone and otherwise UTC.
- **Open question 1 (personal collections)**: Personal collections are excluded from whole-workspace schedules in this release.
- **Open question 2 (SFTP)**: Out of scope. Only S3-compatible destinations are included.
- **Open question 3 (tiered retention)**: Only a simple "keep last N" count is included in this release.
- **Open question 4 ("Last backed up" visibility)**: Shown to anyone who can read the collection, including viewers and guests, as in the PRD persona table. It shows only a relative time.
- **Skipped runs**: A paused or disabled schedule records one Skipped entry per due time. For hourly schedules this is acceptable within the 90-day history window.
- **Failure notification recipients**: The creator is notified only while still an active member who manages at least one of the schedule's collections, so former members are not sent workspace information.
- **Restore attribution**: Revisions and activity created by a restore are attributed to the user who started it.
- **Foreign and pre-rotation archives**: Archives signed for another workspace, or before the server secret was rotated, are handled as "Created outside Scheduled Backups" (see Edge Cases) rather than silently trusted.
- **Non-goals carried over from the PRD**: incremental or differential backups, destinations other than S3-compatible storage, encryption by Outline on the client side, and restore of single paragraphs or revisions.
- **Dependencies**: The feature reuses the existing JSON export format and pipeline, the JSON import pipeline (for restore as new collection), the scheduled job runner and background workers, encrypted field storage, the existing archive reading limits, the existing private-address allowlist, the notification and email system, and audit events.
