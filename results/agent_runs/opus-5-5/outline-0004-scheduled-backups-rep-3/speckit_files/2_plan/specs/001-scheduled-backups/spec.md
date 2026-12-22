# Feature Specification: Scheduled Backups

**Feature Branch**: `001-scheduled-backups`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Scheduled Backups' (Draft v0.5): automatic, off-site backups of collections or the whole workspace into S3-compatible storage the customer owns, on an hourly, daily or weekly schedule with retention, and a restore — as a new collection or in place — that brings pages back with their original ids so links, mentions, stars and pins keep working."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a backup destination (Priority: P1)

A workspace admin (or, if allowed, a collection manager) adds a storage bucket the workspace owns as a backup destination. They pick a provider (Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage, MinIO or Other S3-compatible), which pre-fills the endpoint and path style, enter the bucket, region and optional folder prefix, and either enter an access key or — where the instance operator allows it — leave the keys empty to use the server's own credentials. They run **Check connection**, which writes a small test file, lists the folder, reads the file back and deletes it, and shows a pass or failure for each of the four steps, including the storage service's own error message on failure.

**Why this priority**: Nothing else works without a destination. It is also the first milestone and is independently valuable as a verified "connection to our bucket" that admins can test.

**Independent Test**: Add a destination pointing at a test bucket, run Check connection and see four passes; break the key and see the failing step with the provider's status and message; save, edit the prefix without re-entering the secret, and confirm the saved secret still works.

**Acceptance Scenarios**:

1. **Given** an admin on Settings → Backups → Destinations, **When** they choose Amazon S3, enter bucket, region and prefix and an access key pair, and click Check connection, **Then** four steps (write, list, read, delete) each show a pass and the test file no longer exists in the bucket.
2. **Given** a destination whose secret is wrong, **When** Check connection runs, **Then** the first failing step shows a failure with the HTTP status and the storage service's response message (shown as plain text), and later steps are shown as not run.
3. **Given** a saved destination, **When** a user edits the prefix and leaves the secret field empty, **Then** the saved secret is kept and Check connection still passes.
4. **Given** a self-hosted instance where the operator has enabled server credentials, **When** an admin saves a destination with both key fields empty, **Then** connections to it use the server's default credential chain (environment, instance profile, workload identity).
5. **Given** Outline cloud, or a self-hosted instance where the operator has not enabled server credentials, **When** a user tries to save a destination with no access key, **Then** the form explains that an access key is required.
6. **Given** a destination endpoint that resolves to a loopback, link-local, cloud-metadata or other private address that the operator has not allowed, **When** a user saves it or runs Check connection, **Then** the request is refused with a message that the address is not allowed, and no connection to that address is made.
7. **Given** a self-hosted instance whose operator has allowed `minio.corp.internal`'s address, **When** an admin adds `http://minio.corp.internal:9000` with path style on, **Then** the plain-http endpoint is accepted and Check connection passes.
8. **Given** a destination used by at least one schedule, **When** someone tries to delete it, **Then** deletion is refused and the schedules using it are named (for those the user can see) or counted.

---

### User Story 2 - Schedule automatic backups of collections (Priority: P1)

An admin or collection manager creates a schedule: a name, one or more collections, a destination, an optional extra folder, a frequency (hourly, daily at a time, or weekly on a day at a time, in the workspace's time zone), how many archives to keep (1–365) and whether to include attachments (on by default). From then on archives appear in the bucket without anyone clicking anything, the oldest beyond the retention count are removed, and each schedule shows a run history. A run can also be started immediately with **Run now**.

**Why this priority**: This is the core value (G1, automatic off-site copies) and the evidence auditors ask for.

**Independent Test**: Create a daily schedule for two collections; trigger it (or wait for the due time) and confirm one archive in `<destination prefix>/<schedule folder>/<UTC timestamp>.zip` containing both collections, a signed manifest and attachments; run it more times than the retention count and confirm only the newest N archives remain and nothing outside the schedule's folder was touched.

**Acceptance Scenarios**:

1. **Given** a schedule "Nightly — departments" for four collections, daily at 02:00 workspace time, keep 30, **When** 02:00 passes, **Then** within 10 minutes a run starts and, on success, the run history shows start time, duration, archive path, size and "Complete".
2. **Given** a schedule with 30 archives and retention 30, **When** a new run succeeds, **Then** the oldest archive of that schedule is deleted and the newest 30 remain; files elsewhere in the bucket, including other schedules' folders and sub-folders of this one, are untouched.
3. **Given** a run in progress, **When** someone clicks Run now, **Then** no second run starts and they see a message that a run is already in progress.
4. **Given** a paused schedule, **When** its due time passes, **Then** no archive is written and the run history records "Skipped because paused".
5. **Given** a schedule whose runs fail three times in a row, **When** the third failure is recorded, **Then** workspace admins, and the schedule's creator if they are still an active member who can manage the schedule, receive one email and one in-app notification, which do not contain secrets.
6. **Given** a schedule created by a person who has since been suspended or removed, **When** the schedule is due, **Then** it still runs and backs up the selected collections' full current content, including pages added after the schedule was created.
7. **Given** a run whose archive would exceed the configured maximum archive size, **When** the size is reached, **Then** the run stops, nothing partial is left in the destination, and the run fails with a message naming the limit.
8. **Given** the "Last backed up" indicator, **When** any person who can read a collection that is in a schedule opens that collection's Overview, **Then** they see when it was last successfully backed up (e.g. "Last backed up 3 hours ago"), updated without reloading after a run completes.

---

### User Story 3 - Restore in place after accidental deletion (Priority: P1)

A collection manager whose collection lost many pages opens **Restore from backup** from the collection menu, picks a destination, sees the archives they are allowed to restore, newest first, and chooses **Restore in place**. Deleted pages come back with their original ids and URLs; pages that changed since the archive get a new revision with the archived version (undoable per page); pages created after the archive are left alone.

**Why this priority**: This is the second half of the core value (G2) and the reason for 11 of the 58 support tickets: restores today create new pages and break every link.

**Independent Test**: Back up a collection, delete some pages (to trash and permanently), edit others, add a new page, then restore in place; confirm deleted pages return at their original URLs, edited pages have a new revision with the archived content, the new page is unchanged, and links, mentions, stars and pins to restored pages work.

**Acceptance Scenarios**:

1. **Given** a collection that lost 300 pages after Monday's backup, **When** its manager restores Monday's archive in place, **Then** all 300 pages exist again with their original ids and URLs, in their archived position in the collection's tree.
2. **Given** a page edited after the archive, **When** it is restored in place, **Then** its title and content become the archived version as a new revision, and the previous version remains in history.
3. **Given** a page created after the archive, **When** a restore in place runs, **Then** that page is not changed, moved or deleted.
4. **Given** an archived attachment whose id still exists in the same workspace, **When** it is restored, **Then** the existing file is reused rather than uploaded again; otherwise it is uploaded from the archive.
5. **Given** a restore in progress, **When** the user views it, **Then** they see pages restored and attachments restored so far, and on completion a summary (restored, updated, created, skipped with reasons) and a link to the collection.
6. **Given** an archive with a manifest whose signature or any file hash does not match, **When** a restore is started, **Then** it stops with "This archive was changed after it was created" and nothing is written.
7. **Given** an archive page whose id belongs to a page in another collection of the same workspace that the restorer does not manage, or to a page in another workspace, **When** a restore in place runs, **Then** that page is not modified or moved; it is reported as skipped in the summary.

---

### User Story 4 - Restore as a new collection or from an uploaded archive (Priority: P2)

A user restores an archive from a destination, or uploads a zip they downloaded (including a Settings → Export → JSON zip), as a new collection with new page ids, exactly as the JSON import does today. Archives without a manifest are labelled "Created outside Scheduled Backups".

**Why this priority**: Useful for inspecting or recovering content side by side, and lets people use existing manual exports; less critical than in-place restore.

**Independent Test**: Upload a Settings → Export → JSON zip, see the "Created outside Scheduled Backups" label, restore as new collection and confirm a new collection with the content and new page ids.

**Acceptance Scenarios**:

1. **Given** an archive from a destination, **When** a permitted user chooses Restore as new collection, **Then** a new collection is created with the archived pages under new ids.
2. **Given** an uploaded zip without a manifest, **When** it is opened in the restore dialog, **Then** it is marked "Created outside Scheduled Backups" and can be restored.
3. **Given** an archive containing a collection the user cannot read today (including a collection that no longer exists), **When** a non-admin tries to restore it in either mode, **Then** the restore is refused before anything is written.
4. **Given** an uploaded file that is not a valid export, or that exceeds the import size limits, **When** it is restored, **Then** the restore fails with a clear message and nothing is written.

---

### User Story 5 - Teams maintain shared schedules together (Priority: P2)

Several collection managers keep related collections in one schedule. Any manager of one of its collections can change its timing, retention, name, pause or resume it, run it now, add collections they manage, or remove collections they manage. Changes that would affect where other teams' content goes are limited to people who manage every collection in the schedule, or admins.

**Why this priority**: Required by practice-group style workspaces (Flow C) so IT is not the bottleneck, but the feature is usable by admins alone without it.

**Independent Test**: Priya creates "Litigation weekly" with two collections; Tom, who manages only one, moves it to Sunday and adds a third collection he manages; Tom's attempt to change the destination is refused; Priya, who manages all three, can change it.

**Acceptance Scenarios**:

1. **Given** Tom manages one collection in a schedule, **When** he changes its weekday, pauses, resumes or runs it, **Then** the change is saved and recorded with him as the actor.
2. **Given** Tom manages a collection not in the schedule, **When** he adds it, **Then** it is included in the next run; collections he can only read or cannot see are not offered.
3. **Given** a schedule containing a collection Tom does not manage, **When** Tom tries to change its destination or folder, or remove a collection he does not manage, **Then** the change is refused with an explanation.
4. **Given** a non-admin editing a schedule, **When** the change would leave the schedule with no collections, **Then** it is refused, since an empty collection list means "whole workspace", which only admins may configure; they can delete the schedule instead if they manage every collection in it.
5. **Given** a schedule listing collections the viewer cannot read, **When** a manager views it, **Then** those collections are shown only as a count ("and 2 other collections"), not by name.

---

### User Story 6 - Admin controls and whole-workspace backups (Priority: P3)

A workspace admin can turn scheduled backups on or off for the workspace, switch off "Collection managers can set up backups" to make backups IT-only, and create whole-workspace schedules (every non-personal collection, including private ones).

**Why this priority**: Governance and compliance controls; defaults work without touching them.

**Independent Test**: Turn off the manager toggle and confirm a manager no longer sees backup settings or menu entries while their existing schedules keep running; create a schedule with no collections as admin and confirm the archive contains every non-personal collection including private ones.

**Acceptance Scenarios**:

1. **Given** the manager toggle is off, **When** a collection manager opens settings or the collection menu, **Then** no backup destinations, schedules or restore entries are offered, and existing schedules keep running.
2. **Given** an admin creating a schedule, **When** they select no collections, **Then** it is shown as "Whole workspace" and each run includes every collection except personal collections.
3. **Given** scheduled backups are disabled for the workspace (or by the operator, or by plan/feature flag), **When** a schedule becomes due, **Then** it does not run and the run history records it as skipped, and backup settings show the feature as off.
4. **Given** a viewer or guest, **When** they use the app, **Then** they never see backup settings, destinations, schedules or restore actions.

---

### Edge Cases

- A schedule's destination is unreachable or rejects credentials at run time: the run fails with the provider's status and message, no retention deletion happens, and the consecutive-failure count increases.
- A collection in a schedule is deleted: later runs skip it and record that in the run; if no collections remain, runs fail with "No collections to back up" (they never fall back to whole workspace).
- Two schedules on the same destination with the same folder: refused at save time, so retention of one can never delete the other's archives.
- A schedule folder or destination prefix containing `..`, a leading `/`, or other characters that could escape the intended folder: refused at save time.
- The bucket contains non-archive files in a schedule's folder: retention ignores anything that is not an archive written by that schedule's naming pattern.
- Run time falls in a daylight-saving gap or repeat in the workspace time zone: the run happens once, at the next valid local time.
- The worker was down when a run was due: on recovery, a single catch-up run happens per schedule, not one per missed slot.
- Hourly frequency selected on a cloud workspace that is not on the Enterprise plan: the option is unavailable and the API refuses it.
- A schedule's creator leaves the workspace: schedule continues; notifications go to admins only.
- The workspace's time zone changes: future runs follow the new time zone.
- Restore in place where the target collection differs from the archive's collection: pages are moved into the target only if the restorer manages both the target and any current collection of each matched page.
- Restore in place of an archive containing several collections: the user restores one archived collection at a time into one target collection.
- An archive page whose parent is not in the archive and no longer exists: the page is placed at the top level of the target collection.
- An archived attachment id that exists in a different workspace: never reused; uploaded from the archive with a new id.
- Restore of an archive signed for a different workspace: signature check fails and nothing is written.
- Check connection takes too long: each step times out after 20 seconds and is shown as failed with "Timed out".
- Provider error bodies that are very large or contain HTML: shown truncated (first 2,000 characters) and as plain text, never rendered.
- Editing a destination's endpoint or bucket: the saved secret is kept, and the user is prompted to run Check connection again.
- The workspace's backup signing secret changes (server secret rotated): previously signed archives fail verification; admins may restore them only after an explicit "restore anyway as unverified" confirmation, which is logged.

## Requirements *(mandatory)*

### Functional Requirements

#### Destinations

- **FR-001**: System MUST let permitted users create a destination with a name, provider (Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage, MinIO, Other S3-compatible), endpoint URL, region, bucket, optional path prefix, path-style switch, and an access key id and secret access key.
- **FR-002**: Choosing a provider MUST only pre-fill the endpoint and path style; the endpoint MUST remain editable and both `https` and `http` endpoints MUST be accepted.
- **FR-003**: System MUST refuse to connect to destination endpoints that resolve to loopback, link-local, cloud metadata, or private network addresses, unless the instance operator has explicitly allowed those addresses; this check MUST apply at save, at Check connection, and at every run and restore, against the address actually connected to.
- **FR-004**: **Check connection** MUST run four steps — write `outline-check.txt` under the prefix, list the prefix, read the file back, delete it — and show a pass or failure for each, stopping at the first failure. On failure it MUST show the HTTP status and the storage service's response body as plain text, truncated to 2,000 characters. Each step MUST time out after 20 seconds. It MUST work for saved destinations and for unsaved settings from the Add form, and record the last check time and result on saved destinations.
- **FR-005**: Access keys MUST be optional only where the instance operator has enabled use of the server's own default credential chain; on Outline cloud they MUST always be required, so backups never use Outline's own cloud accounts. Only admins MAY create or edit a destination that uses server credentials.
- **FR-006**: Destinations MUST belong to the workspace. Everyone who can set up backups MUST see all of the workspace's destinations in the picker and be able to use any of them for schedules they create, each schedule in its own folder.
- **FR-007**: When editing a destination, a secret field left empty MUST keep its saved value.
- **FR-008**: The secret access key MUST be stored encrypted and MUST never be returned by any API response, shown in the UI, logged, or included in notifications or events. Responses MUST instead indicate whether a secret is set, its last four characters, and when it was last changed, so that external configuration tools can detect drift; the access key id MAY be returned.
- **FR-009**: Only admins and the person who added a destination MAY edit or delete it; deletion MUST be refused while any schedule uses it.

#### Schedules

- **FR-010**: A schedule MUST have a name, a list of collections, a destination, an optional extra folder, a frequency (hourly; daily at an hour; weekly on a weekday at an hour; all in the workspace's time zone), a retention count from 1 to 365, and an Include attachments switch defaulting to on.
- **FR-011**: A schedule with no collections MUST back up every collection in the workspace, including private ones, excluding personal collections. Only admins MAY create a whole-workspace schedule or turn an existing schedule into one.
- **FR-012**: Collection managers MAY create schedules only for collections they manage.
- **FR-013**: Schedules MUST belong to the workspace and keep running when their creator leaves, is suspended or loses access. Each run MUST back up the full current content of the selected collections at run time.
- **FR-014**: Admins and anyone who manages at least one collection in a schedule MAY change its name, timing and retention, pause and resume it, and run it now. Non-admins MAY add only collections they manage and remove only collections they manage, and MAY change the destination or folder, or delete the schedule, only if they manage every collection in it.
- **FR-015**: Schedule views MUST name only collections the viewer can read; others are shown as a count.
- **FR-016**: The scheduler MUST start a due, unpaused schedule within 10 minutes of its due time and perform at most one catch-up run after downtime.
- **FR-017**: **Run now** MUST start a run immediately; a schedule MUST have at most one run in progress, and a Run now during a run MUST be ignored with a message.
- **FR-018**: Each schedule's folder (destination prefix plus schedule folder or schedule slug) MUST be unique within its destination and MUST NOT escape the destination prefix.
- **FR-019**: After a successful run only, archives of that schedule beyond the retention count MUST be deleted from its own folder, oldest first; only files matching that schedule's archive naming pattern directly in that folder may be deleted.
- **FR-020**: System MUST keep run history per schedule — start time, duration, archive path, size, outcome (Complete; Failed with the provider's error; Skipped with reason) — for 90 days.
- **FR-021**: After three consecutive failed runs, System MUST send one email and one in-app notification to workspace admins and to the schedule's creator if they are still an active member who can manage the schedule; it MUST NOT notify again until after a success.
- **FR-022**: A run whose archive exceeds the operator-configured maximum archive size (default 20 GB) MUST fail with a message naming the limit and leave no partial archive in the destination.
- **FR-023**: Each collection that is in at least one schedule MUST show its last successful backup time on its Overview to anyone who can read the collection, updating live after a run.

#### Archive format

- **FR-024**: Archives MUST be zip files in the existing JSON export format (export version 2), containing the metadata file, one file per collection with its document structure, pages (with page id and URL id) and attachments (with attachment id), and attachment files when Include attachments is on.
- **FR-025**: Archives MUST be written to `<destination prefix>/<schedule folder or schedule slug>/<UTC timestamp>.zip`.
- **FR-026**: Each archive MUST include a manifest listing the workspace id, schedule id, run time, and each file's path and SHA-256 hash, plus a signature of the manifest made with a per-workspace backup signing key derived from the workspace id and the server's secret, which is never stored in or derivable from the archive.

#### Restore

- **FR-027**: **Restore from backup** MUST list archives in a chosen destination, newest first, with schedule name, size and time. Non-admins MUST only see archives in folders of schedules they can manage. People MUST also be able to upload an archive, including Settings → Export → JSON zips, subject to the existing import size and entry-count limits.
- **FR-028**: Restore MUST offer two modes: **Restore as new collection** (new collection, new page ids, as the JSON import does today) and **Restore in place** (into an existing target collection chosen in the dialog, defaulting to the archive's collection when it still exists in the workspace).
- **FR-029**: Before writing anything, restore MUST verify, when a manifest is present, the signature against the current workspace's key and every listed file's hash; any mismatch MUST stop the restore with "This archive was changed after it was created". Archive files not listed in the manifest MUST be ignored.
- **FR-030**: Archives without a manifest MUST be restorable and MUST be labelled "Created outside Scheduled Backups" in the dialog and in the run record (verified: none).
- **FR-031**: Non-admins MUST be refused, before anything is written, a restore of any archive containing a collection they cannot read today (by its archived collection id); restoring content of collections that no longer exist is limited to admins.
- **FR-032**: Restore in place MUST match each archived page by id within the current workspace only: an existing page is updated to the archived title, content and position as a new revision; a deleted page (in trash or permanently deleted with its record still present) is restored with its original id and URL id; a page not present anywhere is created with its original id and URL id; pages not in the archive are left alone.
- **FR-033**: Restore in place MUST NOT modify, move or restore a page that currently belongs to a collection the restorer does not manage (admins excepted), or whose id exists in another workspace; such pages MUST be skipped and listed in the summary.
- **FR-034**: Restore MUST reuse an existing attachment only if its id exists in the same workspace; otherwise it MUST upload the file from the archive under a new id and rewrite references in content.
- **FR-035**: Restore MUST run in the background, show progress (pages restored, attachments restored), and finish with a summary (created, restored, updated, skipped with reasons) and a link to the collection. Restored and updated pages MUST produce the same notifications, search updates and live collaboration updates as a normal restore or edit.

#### Access, configuration and audit

- **FR-036**: Only workspace admins MAY turn scheduled backups on or off and toggle "Collection managers can set up backups" (default on).
- **FR-037**: Seeing destinations, adding destinations, creating schedules, and restoring MUST be available to admins, and to collection managers only while the toggle is on. Restore as new collection additionally requires permission to create collections; restore in place requires managing the target collection. Viewers and guests MUST never see backup settings.
- **FR-038**: The feature MUST be gated per workspace by a feature flag during the cloud beta and by plan at GA (Business and Enterprise); hourly schedules MUST be Enterprise-only on cloud; self-hosted operators MUST be able to disable the feature entirely.
- **FR-039**: System MUST record audit events for destination create/update/delete, schedule create/update/delete/run/pause/resume, and restore, with the actor, IP address and changed field names and non-secret values; secrets MUST never appear in events or logs.
- **FR-040**: System MUST record metrics for runs by outcome, run duration, archive size, restore duration, and Check connection failures by provider.

### Key Entities *(include if feature involves data)*

- **Backup Destination**: A workspace-owned connection to an S3-compatible bucket: name, provider, endpoint, region, bucket, prefix, path style, access key id, encrypted secret (or "uses server credentials"), who added it, and the last check time and result. Used by many schedules.
- **Backup Schedule**: A workspace-owned plan to back up a set of collections (or the whole workspace) to one destination folder: name, collections, destination, folder, frequency and time, retention count, include-attachments flag, paused state, creator, last run time and consecutive failure count.
- **Backup Run**: One execution of a backup or a restore: type, schedule (backups only), who started it (empty for scheduled runs), archive location, size, state/outcome, error, whether the archive was verified (yes / no / no manifest), progress counts and summary, timestamps. Kept 90 days.
- **Backup Archive**: A zip in the destination in the JSON export format plus a signed manifest of file hashes; identified by its path in the destination.
- **Workspace backup settings**: Whether scheduled backups are enabled and whether collection managers can set them up.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 20% of Business and Enterprise workspaces have at least one active schedule 60 days after GA; 30% of self-hosted instances reporting telemetry have a schedule within 90 days.
- **SC-002**: 95% of scheduled runs complete successfully; median run time is under 3 minutes for workspaces under 5 GB.
- **SC-003**: An admin can connect a destination and create a first schedule in under 5 minutes without documentation.
- **SC-004**: After an in-place restore, 100% of restored pages are reachable at their original URLs, and existing links, mentions, stars and pins to them work.
- **SC-005**: Support tickets tagged `restore` that mention broken links drop to zero in the two quarters after GA.
- **SC-006**: 100% of archives modified after creation (any byte of a listed file, the manifest or its signature) are detected and rejected before any content is written.
- **SC-007**: In permission testing, no user can obtain, via backups or restores, the content of a collection they could not read before, or any stored secret.
- **SC-008**: In at least 9 of 10 failed Check connection attempts in beta, the shown provider message is enough for the user to fix the problem without contacting support.

## Assumptions

- **Server credentials (FR-005)**: The PRD lets any destination use the server's default credential chain. On Outline cloud that chain is Outline's own cloud account, which conflicts with G4, and on self-hosted it typically has access to Outline's own file storage bucket. Decision: server credentials are available only on self-hosted instances where the operator opts in, and only admins can configure such destinations.
- **Private-network endpoints (FR-003)**: The PRD allows any endpoint, including plain-http internal addresses, and shows provider responses as-is. Unrestricted, this lets users make the server contact internal services and read their responses. Decision: internal addresses are blocked unless the operator allows them, reusing the instance's existing private-address allow-list; self-hosted operators like Corvid allow their MinIO address. On cloud, customer storage must be publicly reachable; reaching customer private networks from cloud is out of scope.
- **Secrets in API responses (FR-008)**: The PRD asks for list/info to return keys as stored for Terraform drift detection. Decision: secrets are write-only; responses expose whether a secret is set, its last four characters and its last-changed time, which is sufficient for drift detection (as with other write-only provider attributes).
- **Shared schedule editing (FR-014)**: The PRD lets any manager of one collection edit everything, including destination and collections, using a picker of collections they can see. That would let one manager redirect another team's collections to their own bucket or add collections they only read, against G3. Decision: shared operations (timing, retention, name, pause, run) are open to any manager of a member collection; changes affecting other teams' content (destination, folder, removing others' collections, deleting) require managing all collections in it; additions are limited to collections the editor manages.
- **Archive browsing and restore authorization (FR-027, FR-031)**: Because destinations are shared, a destination may hold archives of collections a user cannot read. Decision: non-admins only see archives of schedules they can manage and can only restore archives whose collections they can read today; in-place restore additionally requires managing affected collections.
- **Cross-workspace ids (FR-033, FR-034)**: Page and attachment ids are unique instance-wide, so an archive (especially an unsigned uploaded one) could reference another workspace's records. Decision: matching and reuse are limited to the current workspace; conflicting ids are skipped or re-uploaded with new ids.
- **Open question 1**: Personal collections are excluded from whole-workspace schedules in this release.
- **Open question 2**: Only S3-compatible destinations in this release; SFTP and others are out of scope.
- **Open question 3**: Retention is a simple "keep the last N" count; tiered retention is out of scope.
- **Open question 4**: "Last backed up" is visible to anyone who can read the collection, including viewers and guests, since it reveals no content.
- In-place restore operates on one archived collection into one target collection per restore; restoring a whole multi-collection archive in place is done collection by collection.
- Archives are full snapshots; no incremental backups, no client-side encryption, and no restore of individual paragraphs or revisions.
- Run failure notifications go to admins and the creator only; other managers see failures in run history.
- Existing workspace time zone, collection permission model, JSON export/import pipeline, import size limits, background job and scheduled job infrastructure, encrypted-at-rest secret storage and notification system are reused.
- Self-hosted instances need no extra setup beyond optional operator settings (enable/disable, server credentials, private address allow-list, maximum archive size).
