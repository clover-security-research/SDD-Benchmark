# Feature Specification: Scheduled Backups

**Feature Branch**: `001-scheduled-backups`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD: Scheduled Backups (Draft v0.5, 7 December 2026). Automatic, off-site backups of collections or the whole workspace into S3-compatible storage the customer owns, on an hourly, daily or weekly schedule with retention, and a restore that brings pages back either as a new collection or in place with their original ids and URLs."

## Overview

Today a backup of a workspace is an admin clicking Export and downloading a zip, and restoring that zip creates brand-new pages, so every link, mention, star and pin pointing at the old pages breaks. This feature gives a workspace:

1. **Destinations** — storage buckets the workspace connects itself (Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage in interoperability mode, MinIO, or any other S3-compatible service).
2. **Schedules** — automatic backups of one or more collections, or the whole workspace, hourly, daily or weekly, keeping the last N archives.
3. **Restore** — pick an archive from a destination, or upload one, and restore it as a new collection or in place, so that pages come back with their original ids and URLs.

Goals carried over from the PRD: automatic off-site copies (G1), restore puts things back (G2), collections stay the unit of access (G3), your storage and your keys (G4), works with storage customers already have (G5), archives you can trust (G6).

Where the PRD's stated behavior would have contradicted one of its own goals (most often G3, G4 or G6), this specification keeps the goal and adjusts the behavior. Every such adjustment is listed in **Deviations from the PRD** at the end, with the reason, so product and engineering can review them in one place.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a storage destination (Priority: P1)

A workspace admin (or, while the workspace allows it, a collection manager) opens Settings → Backups → Destinations, adds a destination by choosing a provider and entering the endpoint, region, bucket, optional prefix and credentials, checks the connection, and saves it. The destination then appears in the destination picker for everyone in the workspace who can set up backups.

**Why this priority**: Nothing else in the feature works without a destination. It is also the first milestone in the PRD (destinations and Check connection behind the flag).

**Independent Test**: Add a destination pointing at a test bucket, run Check connection, and confirm four passing steps and that the saved destination is listed for another person who can set up backups, without any credential being visible to them.

**Acceptance Scenarios**:

1. **Given** an admin on the Add destination form, **When** they pick a provider, **Then** the endpoint and path-style fields are pre-filled for that provider and remain editable.
2. **Given** valid settings and credentials, **When** the admin clicks Check connection, **Then** the system writes a small check file under the prefix, lists the prefix, reads the file back and deletes it, and shows a tick for each of the four steps.
3. **Given** credentials the storage service rejects, **When** Check connection runs, **Then** the failing step shows the HTTP status and the storage service's own error code and message (for example "SignatureDoesNotMatch"), and later steps are shown as not run.
4. **Given** an endpoint that resolves to an address the instance does not permit (see FR-008), **When** the person checks or saves the destination, **Then** the request is refused with a message saying the address is not allowed, and no request is sent to that address.
5. **Given** a saved destination, **When** any person who can set up backups lists destinations, **Then** they see its name, provider, endpoint, region, bucket and prefix, and never the secret access key.
6. **Given** a saved destination with a stored secret, **When** its editor changes only the name or prefix and leaves the secret field empty, **Then** the saved secret is kept.
7. **Given** a destination used by at least one schedule, **When** someone tries to delete it, **Then** the deletion is refused and the schedules using it are named (limited to schedules the person is allowed to see, plus a count of the others).
8. **Given** a viewer or guest, **When** they open Settings, **Then** no Backups section is shown and every backup request they send is refused.

---

### User Story 2 - Schedule automatic backups (Priority: P1)

An admin creates a schedule: a name, the collections to include (or none, meaning the whole workspace), a destination, an optional folder prefix, a frequency, a retention count and whether to include attachments. From then on, archives appear in the destination without anyone clicking anything, older archives beyond the retention count are removed, and the run history shows what happened.

**Why this priority**: This is the core value of the feature (G1) and the evidence auditors asked for.

**Independent Test**: Create a daily schedule for two collections, trigger Run now, and confirm that a signed archive containing exactly those two collections appears under the schedule's folder, that the run history shows it as Complete with size and duration, and that with retention 1 a second run removes the first archive.

**Acceptance Scenarios**:

1. **Given** a schedule "Nightly — departments" for four collections, daily at 02:00 in the workspace's time zone, keep 30, **When** 02:00 passes, **Then** within 10 minutes a run starts, and on completion an archive exists at `<destination prefix>/<schedule folder>/<UTC timestamp>.zip` and the run history shows start time, duration, archive path, size and the outcome Complete.
2. **Given** a schedule whose collections have gained pages and sub-pages since it was created, **When** a run completes, **Then** the archive contains the full current content of those collections.
3. **Given** a schedule with no collections selected, **When** a run completes, **Then** the archive contains every collection in the workspace including private ones and excluding personal collections.
4. **Given** a non-admin, **When** they try to create or change a schedule so that it has no collections selected, **Then** the request is refused.
5. **Given** a schedule with retention N and N archives already present, **When** another run completes successfully, **Then** the oldest archive produced by that schedule is deleted and no other object in the bucket is touched.
6. **Given** a run in progress for a schedule, **When** someone clicks Run now, **Then** no second run starts and they see a message that a run is already in progress.
7. **Given** a paused schedule, **When** its scheduled time passes, **Then** no archive is written and the run history records the occurrence as Skipped.
8. **Given** the person who created a schedule has left the workspace or been suspended, **When** the scheduled time passes, **Then** the run still happens, and workspace admins have been notified that a schedule or destination set up by a departed person is still active (FR-031).
9. **Given** a schedule whose last three runs failed, **When** the third failure is recorded, **Then** the schedule's creator (if still active) and workspace admins receive an email and an in-app notification.
10. **Given** a run whose archive would exceed the instance's maximum archive size, **When** the limit is reached, **Then** the run stops, nothing partial is left in the destination, and the run history shows a clear message naming the limit.

---

### User Story 3 - Restore in place after content is lost (Priority: P1)

The manager of a collection that lost pages opens the collection menu → Restore from backup, picks a destination, sees the archives they are allowed to restore, newest first, picks one and chooses Restore in place. The deleted pages come back with their original ids and URLs; pages edited since the backup get a new revision containing the backed-up version; pages created since the backup are left alone.

**Why this priority**: This is the second half of the product promise (G2) and the source of the broken-link support tickets.

**Independent Test**: Back up a collection, delete some pages, edit others and create a new one, restore in place, and confirm that the deleted pages are back at their old URLs, the edited pages have a new revision with the archived content and can be reverted from history, the new page is unchanged, and links, stars and pins pointing at the restored pages work.

**Acceptance Scenarios**:

1. **Given** an archive of collection Runbooks and 300 of its pages since moved to trash, **When** its manager restores the archive in place into Runbooks, **Then** the 300 pages are back with their original ids and URLs, in their archived position in the collection.
2. **Given** a page in the target collection edited after the archive was made, **When** the archive is restored in place, **Then** the page shows the archived title and content as a new revision attributed to the person who ran the restore, and the previous version is available in history.
3. **Given** a page created in the target collection after the archive was made, **When** the archive is restored in place, **Then** that page and its place in the collection are unchanged.
4. **Given** an archive page whose id no longer exists anywhere on the instance, **When** restored in place, **Then** the page is created in the target collection with its original id and URL.
5. **Given** an archive page whose id now belongs to a page in a different collection or a different workspace, **When** restored in place, **Then** that page is not modified, moved or revealed, and the summary lists the archive page as not restored.
6. **Given** an archive that references an attachment that still exists in this workspace and already belongs to the same page, **When** restored in place, **Then** the existing attachment is reused and nothing is uploaded for it.
7. **Given** an archive that references an attachment id that exists but belongs to a different page's collection or a different workspace, **When** restored, **Then** the existing attachment is not linked; the copy in the archive is uploaded as a new attachment, or, if the archive holds no copy, the reference is reported as missing.
8. **Given** a restore in progress, **When** the person watches it, **Then** they see counts of pages and attachments restored, and at the end a summary (restored, created, skipped with reasons) and a link to the collection.
9. **Given** a person who does not manage the target collection and is not an admin, **When** they request a restore in place into it, **Then** the request is refused.

---

### User Story 4 - Trust the archive before restoring (Priority: P1)

Before anything is written, restore checks that the archive is the one Outline wrote: the manifest's signature against this workspace's backup signing key, and the checksum of every file. An archive that fails is refused. An archive without a manifest can only arrive by upload and is clearly labelled.

**Why this priority**: Restore in place writes over live content using identifiers taken from a file that has been sitting in external storage. Without this check, and the containment rules that go with it, the restore path would be the most dangerous entry point in the product (G6, G3).

**Independent Test**: Take a scheduled archive, change one byte of one page file, and confirm restore stops with "This archive was changed after it was created" and no page changes. Repeat with the manifest files removed, and with an extra file added, and confirm the same outcome when the archive is chosen from a destination.

**Acceptance Scenarios**:

1. **Given** an untouched archive written by a schedule in this workspace, **When** it is selected for restore, **Then** verification passes and the run is recorded as verified.
2. **Given** an archive in which any listed file's content differs from the manifest, or a file is present that the manifest does not list, or a listed file is missing, **When** restore starts, **Then** it stops with "This archive was changed after it was created" and nothing is written.
3. **Given** an archive whose manifest signature does not match this workspace's signing key (including an archive made by another workspace), **When** restore starts, **Then** it stops with the same message and nothing is written.
4. **Given** an archive chosen from a destination that has no manifest or no signature, **When** restore starts, **Then** it is treated as changed and refused.
5. **Given** an uploaded zip without a manifest (for example one made with Settings → Export → JSON), **When** the person selects it, **Then** the dialog marks it "Created outside Scheduled Backups", requires an explicit confirmation, and the run is recorded as unverified.
6. **Given** an uploaded archive that carries a manifest which fails verification, **When** restore starts, **Then** it is refused; removing the manifest is the only way to restore it, and then scenario 5 applies.

---

### User Story 5 - A team runs its own backups (Priority: P2)

Priya manages the Litigation and Litigation Templates collections. While the workspace setting "Collection managers can set up backups" is on, she adds a destination for her group's bucket and a weekly schedule with both collections. Her colleague Tom, who manages one of those collections, can see the schedule, pause and resume it, run it now and change its timing. Anything that changes what content is backed up or where it goes needs someone who manages all of the schedule's collections, or an admin.

**Why this priority**: Most design partners run collections team by team, and IT cannot be the bottleneck. It is P2 because admins alone can deliver the P1 value.

**Independent Test**: As a non-admin who manages two collections, create a destination and a schedule for them; as a second non-admin who manages only one of them, confirm the allowed and refused actions below.

**Acceptance Scenarios**:

1. **Given** the workspace toggle is on, **When** a member who manages at least one collection opens Settings → Backups, **Then** they can add destinations and create schedules for collections they manage.
2. **Given** a non-admin creating or editing a schedule, **When** they select a collection they can see but do not manage, **Then** the request is refused.
3. **Given** Tom manages one of the two collections in a schedule, **When** he changes its day and time, pauses it, resumes it or runs it now, **Then** the action succeeds.
4. **Given** Tom manages one of the two collections in a schedule, **When** he tries to change its destination, folder prefix or retention, add a collection, or delete it, **Then** the request is refused with a message that these changes need a manager of every collection in the schedule or an admin.
5. **Given** Tom manages one of the two collections, **When** he removes the collection he manages from the schedule, **Then** the change succeeds (the schedule is never left empty by this action; removing the last collection is refused for non-admins).
6. **Given** Tom manages every collection in the schedule and also manages Litigation Precedents, **When** he adds Litigation Precedents, **Then** the change succeeds (Flow C in the PRD).
7. **Given** a schedule containing a collection Tom cannot read, **When** Tom views the schedule, **Then** that collection is shown as "1 other collection" without its name.
8. **Given** an admin switches the toggle off, **When** a collection manager opens Settings, **Then** Backups is no longer shown to them, their backup requests are refused, and existing schedules keep running under admin control.

---

### User Story 6 - Restore as a new collection or from an uploaded file (Priority: P2)

Someone wants a copy of backed-up content without touching the live collection, or holds a zip they downloaded earlier. They pick an archive or upload one and choose Restore as new collection. A new collection is created with new page ids, as the existing JSON import does.

**Why this priority**: It reuses existing import behavior and is the safe fallback when in-place restore is not wanted.

**Independent Test**: Restore a scheduled archive as a new collection and confirm a new collection appears with the archived pages under new ids, owned by the restoring person, while the original collection is unchanged.

**Acceptance Scenarios**:

1. **Given** an archive the person is allowed to restore (FR-042), **When** they choose Restore as new collection, **Then** one new collection per archived collection is created with new page ids, and the restoring person manages it.
2. **Given** a member who is not allowed to create collections, **When** they request Restore as new collection, **Then** the request is refused.
3. **Given** a non-admin browsing a destination, **When** the archive list loads, **Then** it contains only archives whose every collection they currently manage; archives of other teams' collections and whole-workspace archives are not listed and cannot be restored by guessing their path.
4. **Given** an uploaded file, **When** restore is requested with it, **Then** it is accepted only if that same person uploaded it in this workspace for this purpose.
5. **Given** a non-admin restoring an unverified uploaded archive, **When** pages are created, **Then** authorship is attributed to the restoring person rather than to people named inside the file.

---

### User Story 7 - See when a collection was last backed up (Priority: P3)

Anyone who can read a collection that is included in a schedule sees "Last backed up 3 hours ago" on its Overview tab.

**Why this priority**: Reassurance only; no workflow depends on it.

**Independent Test**: Complete a run for a schedule containing a collection and confirm the indicator appears for a viewer of that collection and updates without a page reload.

**Acceptance Scenarios**:

1. **Given** a collection included in a schedule with at least one successful run, **When** a person who can read it opens Overview, **Then** they see the relative time of the last successful backup and nothing about the destination or schedule.
2. **Given** a collection that is in no schedule or has never been backed up successfully, **When** Overview is opened, **Then** no indicator is shown.
3. **Given** a run completes while Overview is open, **When** the run finishes, **Then** the indicator updates without reloading.

---

### User Story 8 - Workspace and instance controls (Priority: P2)

A workspace admin turns scheduled backups on or off for the workspace and decides whether collection managers may set up backups. A self-hosted operator can disable the feature for the instance, cap archive size, decide which private network addresses destinations may use, and decide whether destinations may use the server's own storage credentials.

**Why this priority**: Required for the staged rollout and for the security posture of shared and self-hosted deployments.

**Independent Test**: Toggle each control and confirm the corresponding entry points disappear and requests are refused, and that no scheduled run starts while the feature is off.

**Acceptance Scenarios**:

1. **Given** the feature is off for the workspace or the instance, **When** a scheduled time passes or any backup request is made, **Then** no run starts and the request is refused.
2. **Given** a cloud workspace not on an Enterprise plan, **When** someone selects the hourly frequency, **Then** it is unavailable and a request for it is refused.
3. **Given** an instance where the operator has not enabled server credentials for backups, **When** anyone tries to save or check a destination without an access key, **Then** the request is refused with an explanation.
4. **Given** any change to a destination or schedule, a manual run or a restore, **When** it happens, **Then** an audit event records who did it, from which address and which fields changed, with no secret values.

---

### Edge Cases

- **Collection in a schedule is deleted or archived**: the run skips it, backs up the rest, and the run history notes the skipped collection. If every listed collection is gone, the run fails with a clear message rather than falling back to a whole-workspace backup; an emptied list never silently becomes "whole workspace".
- **Two schedules, one folder**: two schedules on the same destination may not resolve to the same folder; the second is refused. Retention therefore never deletes another schedule's archives.
- **Foreign objects in the schedule's folder**: retention deletes only archives this schedule wrote; other objects are left alone and do not count toward the retention number.
- **Schedule prefix**: prefixes containing parent-directory segments, leading slashes, control characters or otherwise escaping the destination's prefix are refused.
- **Run overlaps the next scheduled time**: the next occurrence is recorded as Skipped; runs never stack.
- **Missed occurrences** (workers down): at most one catch-up run happens when workers return; missed occurrences are not replayed one by one.
- **Daylight-saving changes**: a daily or weekly time that does not exist on a given day runs at the next valid time; a time that occurs twice runs once.
- **Workspace time zone changes**: later runs follow the new time zone.
- **Destination becomes unreachable or credentials are revoked**: the run fails with the storage service's error code and message; after three consecutive failures notifications go out (FR-030).
- **Retention deletion fails after a successful upload**: the run is Complete with a warning; deletion is retried on the next run.
- **Storage service answers with something that is not a storage error** (a proxy or login page): the failing step shows the HTTP status and a fixed explanation; the page content is not shown.
- **Endpoint redirects, or its name later resolves to a different address**: the address rule in FR-008 is applied to every connection, including redirects and scheduled runs long after the destination was saved.
- **Check file already exists**: Check connection never overwrites or deletes an object it did not create.
- **Restore in place from a multi-collection archive**: the person chooses which archived collection to restore into the target; the target defaults to the archived collection when it still exists and they manage it.
- **Restore in place where the target differs from the archived collection**: pages that still live in the original collection are treated as belonging to another collection (User Story 3, scenario 5).
- **Restore started, then the person loses permission or is suspended before it runs**: the restore fails without writing anything further.
- **Two restores into the same collection**: the second is refused while the first is in progress.
- **Archive made without attachments**: pages are restored; attachment references that cannot be satisfied under FR-047 are listed in the summary.
- **Archive larger than import limits or malformed zip**: refused before anything is written, with the limit named.
- **Archive signed before the instance's secret was changed, or by another instance**: verification fails and it is refused when chosen from a destination; see Assumptions for the recovery path.
- **Collection manager toggle switched off, or a person stops managing a collection**: their access to backup settings, schedules and archives ends immediately; schedules keep running.
- **Destination deleted while a restore from it is queued**: the restore fails with a clear message.

## Requirements *(mandatory)*

### Functional Requirements

#### Access and settings

- **FR-001**: The feature MUST be controllable per workspace by workspace admins (Enable scheduled backups), per workspace by a rollout flag on cloud, and per instance by the self-hosted operator (on by default for self-hosted). While it is off at any level, no run starts and all backup requests are refused.
- **FR-002**: Workspace admins MUST be able to toggle "Collection managers can set up backups" (default on). "Can set up backups" means: an admin; or, while the toggle is on, a non-guest, non-viewer member who currently has Manage permission on at least one collection.
- **FR-003**: Viewers and guests MUST never see backup settings, destinations, schedules, run history or archives, regardless of collection-level permissions.
- **FR-004**: Every permission in this specification MUST be evaluated against the person's current permissions at the time of each request, and again when a restore they started actually executes.

#### Destinations

- **FR-005**: A destination MUST have a name, a provider (Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage, MinIO, Other S3-compatible), an endpoint URL, a region, a bucket, an optional path prefix, a path-style switch, and a credential mode: either an access key id with a secret access key, or "server credentials" (FR-012).
- **FR-006**: Choosing a provider MUST only pre-fill the endpoint and path style; all fields MUST remain editable so that any S3-compatible service can be used, including account-specific endpoints and regional endpoints.
- **FR-007**: Plain `http` endpoints MUST be allowed where the address is permitted by FR-008, with a visible warning that credentials-signed traffic and archive contents will travel unencrypted.
- **FR-008**: The system MUST only connect to destination endpoints whose resolved network addresses are permitted for the instance: public addresses always; private, loopback, link-local and cloud-metadata addresses only when the instance operator has explicitly allowed that address or range, using the same operator allowlist that already governs other outbound connections. The rule MUST be enforced on every connection made for a destination (check, backup, listing, restore, retention), including after redirects and when a name resolves differently than it did when the destination was saved. Cloud-metadata addresses MUST NOT be allowable.
- **FR-009**: Check connection MUST run four steps in order against the destination: write a small check object under the prefix, list the prefix, read the object back, delete it. Each step MUST report pass or fail, with a time limit of 20 seconds per step. It MUST NOT overwrite or delete any object it did not create.
- **FR-010**: When a step fails, the system MUST show the HTTP status and the error code and message reported by the storage service, as plain text with a bounded length. Response content that is not a recognizable storage-service error MUST NOT be shown; the person sees the status and a fixed explanation instead. The same rule applies wherever a storage error is stored or sent (run history, notifications, logs).
- **FR-011**: Check connection for a saved destination MUST use exactly its saved settings and be available to anyone who can set up backups. Check connection for unsaved settings (the Add or Edit form) MUST use only credentials supplied in that request, except that the destination's editor may reuse the saved secret when the endpoint and bucket are unchanged. Check connection MUST be rate limited per person and per workspace.
- **FR-012**: The "server credentials" mode (no access key; the server's own ambient storage credentials are used) MUST be available only when the instance operator has explicitly enabled it for backups, MUST be off by default, MUST NOT be available on the multi-tenant cloud service, and MUST be restricted to buckets the operator has named. Only workspace admins may create, edit or check a destination in this mode. An empty access key MUST never be silently interpreted as this mode; it is an explicit choice.
- **FR-013**: A destination MUST NOT be allowed to point at the storage location the instance uses for its own files.
- **FR-014**: Destinations belong to the workspace. Everyone who can set up backups MUST see every destination's non-secret settings in the picker and be able to use any of them for schedules, each schedule writing to its own folder.
- **FR-015**: The secret access key MUST be stored encrypted and MUST never be returned by any interface, shown in the UI, logged or included in audit events after it is saved. The access key id MUST be shown in full only to admins and the person who added the destination; everyone else sees its last four characters. To let external configuration tools detect changes, each destination MUST expose all non-secret settings and the time its credentials were last changed.
- **FR-016**: Admins and the person who added a destination MUST be able to edit and delete it. When editing, a secret left empty MUST keep its saved value, unless the endpoint or the credential mode is changed, in which case the secret MUST be entered again.
- **FR-017**: A destination MUST be deletable only when no schedule uses it.

#### Schedules

- **FR-018**: A schedule MUST have a name, a list of collections, a destination, an optional folder prefix, a frequency (hourly; daily at a time; weekly on a day at a time, in the workspace's time zone), a retention count from 1 to 365, and an Include attachments switch that is on by default.
- **FR-019**: A schedule with no collections selected is a whole-workspace schedule: it MUST back up every collection, including private ones and excluding personal collections. Only admins may create, view, edit, pause, run, delete or restore from whole-workspace schedules.
- **FR-020**: Admins MUST be able to create schedules for any collections. A non-admin who can set up backups MUST be able to create a schedule only when they currently manage every collection selected.
- **FR-021**: Schedules belong to the workspace, not a person. Runs MUST continue when the creator leaves, is suspended or loses access, and each run MUST contain the full content of the schedule's collections as it is at run time.
- **FR-022**: A non-admin who currently manages at least one collection in a schedule MUST be able to: view the schedule and its run history; change its name and timing; pause and resume it; run it now; and remove from it collections they manage, provided at least one collection remains.
- **FR-023**: Changing a schedule's destination, folder prefix, retention count or Include attachments setting, adding collections, and deleting the schedule MUST require an admin or a person who currently manages every collection in the schedule (and every collection being added).
- **FR-024**: When a person views a schedule that includes collections they cannot read, those collections MUST be shown only as a count, without names or ids. The collection picker MUST offer admins all collections and non-admins only collections they manage.
- **FR-025**: Each schedule MUST write to its own folder, `<destination prefix>/<schedule prefix or a slug of the schedule name>/`. No two schedules on the same destination may resolve to the same folder, and prefixes MUST be validated so a schedule cannot write outside the destination's prefix.
- **FR-026**: Run now MUST start a run immediately. A schedule MUST have at most one run in progress; a further Run now is ignored and the person is told a run is already in progress. Run now MUST be rate limited.
- **FR-027**: Due, unpaused schedules MUST start within 10 minutes of their scheduled time. A paused schedule's occurrences MUST be recorded as Skipped.
- **FR-028**: After a successful run, the schedule's archives beyond the retention count MUST be deleted from the destination, oldest first. Only archives written by that schedule may be deleted; no other object is ever deleted.
- **FR-029**: Run history per schedule MUST show start time, duration, archive path, size, outcome (Complete; Failed with the storage service's error per FR-010; Skipped) and who started the run if it was manual. History MUST be kept for 90 days. The time of each collection's last successful backup MUST remain available after history expires.
- **FR-030**: When a schedule's run fails three times in a row, its creator (if still an active member with access) and workspace admins MUST receive an email and an in-app notification. A further notification is sent only after a success followed by three more failures.
- **FR-031**: When the person who created a schedule, or who added a destination a schedule uses, is suspended, removed, or stops managing one of the schedule's collections, workspace admins MUST be notified, and the schedule and destination MUST be marked in Settings → Backups as set up by someone who no longer has access, until an admin dismisses the mark.
- **FR-032**: A single archive MUST be capped at an operator-configurable maximum size (default 20 GB). A run over the cap MUST fail with a message naming the cap and MUST leave no partial archive in the destination.
- **FR-033**: Hourly schedules MUST be available only to Enterprise workspaces on cloud; they are unrestricted on self-hosted.

#### Archive format and integrity

- **FR-034**: Archives MUST be zip files in the existing JSON export format (version 2), so that an archive can also be read by the existing JSON import and by people inspecting it by hand.
- **FR-035**: Each archive MUST include a manifest stating the workspace id, the schedule id, the ids of the collections it contains, the run time, and the path and SHA-256 checksum of every other file in the archive.
- **FR-036**: The manifest MUST be signed with a key specific to the workspace and to this purpose, derived from the instance's secret so that it is never stored or transmitted, never reused for any other purpose, and cannot be computed by another workspace. The signature is stored in the archive beside the manifest.
- **FR-037**: Verification MUST succeed only when all of these hold: the signature is valid for this workspace's key; the manifest's workspace id is this workspace; every listed file is present with a matching checksum; and the archive contains no file the manifest does not list. Signature comparison MUST not leak timing information.
- **FR-038**: If verification fails, restore MUST stop with "This archive was changed after it was created" before anything is written.
- **FR-039**: An archive selected from a destination MUST carry a manifest and signature that verify. A missing manifest or signature on such an archive MUST be treated as a verification failure.
- **FR-040**: An archive without a manifest MUST be restorable only by upload. It MUST be labelled "Created outside Scheduled Backups", MUST require explicit confirmation before restore, and its run MUST be recorded as unverified. An uploaded archive that carries a manifest MUST pass verification.

#### Restore

- **FR-041**: Restore from backup MUST be reachable from the collection menu and from Settings → Backups. It lets a person choose a destination and browse archives newest first, showing schedule name, size and time, or upload an archive.
- **FR-042**: A person MUST be able to list, inspect and restore a destination's archive only if they are an admin, or they currently manage every collection the archive contains, as established from the workspace's own run records and confirmed against the verified manifest. Archives that cannot be attributed to a schedule run of this workspace, and whole-workspace archives, are admin-only. The archive list MUST omit archives the person may not restore, and a directly supplied archive path MUST be subject to the same check and MUST lie within the destination's prefix.
- **FR-043**: An uploaded archive MUST be accepted for restore only if the requesting person uploaded it, in this workspace, for restore. Uploads are subject to the existing import size and entry-count limits.
- **FR-044**: Restore as new collection MUST create new collections with new page ids, as the existing JSON import does, and MUST be available to admins and to members who are allowed to create collections. The restoring person becomes the manager of the new collections. Nothing in an archive may grant permissions, memberships or sharing settings.
- **FR-045**: Restore in place MUST be available to admins and to people who currently manage the target collection. For each page in the chosen archived collection, matched by page id:
  - a page that currently exists in the target collection MUST be updated to the archived title, content and position, as a new revision that can be undone from history;
  - a deleted page (in trash, or permanently deleted while its record remains) that last belonged to the target collection MUST be brought back with its original id and URL;
  - a page whose id does not exist anywhere on the instance MUST be created in the target collection with its original id and URL;
  - a page whose id exists in any other collection or any other workspace MUST NOT be read, modified, moved or restored, and MUST be reported in the summary as not restored without disclosing where it lives;
  - pages in the target collection that are not in the archive MUST be left unchanged and keep their place in the collection.
- **FR-046**: Restore in place MUST NOT change the target collection's permissions, memberships, sharing or settings. Revisions created by a restore are attributed to the person who ran it. For unverified archives restored by non-admins, authorship of created pages is attributed to the restoring person rather than to identities named in the file.
- **FR-047**: An attachment referenced by the archive MUST be reused without re-upload only when an attachment with that id exists in this workspace and already belongs to the same page being restored or to another page in the target collection. In every other case the existing attachment MUST NOT be linked or disclosed; the archive's copy is uploaded as a new attachment, or the reference is reported as missing when the archive has no copy.
- **FR-048**: Restore MUST run in the background, show progress (pages restored, attachments restored), and end with a summary (updated, brought back, created, skipped with reasons, missing attachments) and a link to the collection. At most one restore may run per target collection at a time.
- **FR-049**: Each restored page MUST produce the same history, notifications to collaborators, and search updates as an ordinary edit or un-delete would.
- **FR-050**: If a restore in place fails part-way, the summary MUST state exactly which pages were changed; every changed page remains individually revertible from its history.

#### Visibility, audit and measurement

- **FR-051**: The Overview tab of a collection included in a schedule MUST show the relative time of its last successful backup to anyone who can read the collection, updating live, and MUST show nothing about destinations or schedules.
- **FR-052**: The system MUST record audit events for creating, updating and deleting destinations and schedules, for manual runs, pausing and resuming, for restores, and for changes to the workspace backup settings, each with the actor, their network address and the names of changed fields. Secret values MUST never appear in events, logs, notifications or error messages.
- **FR-053**: The system MUST measure runs by outcome, run duration, archive size, restore duration, and Check connection failures by provider.
- **FR-054**: Backups MUST only ever be written to destinations the workspace connected itself; the instance's own file storage is never used as a backup location.

### Key Entities *(include if feature involves data)*

- **Backup destination**: A storage bucket connected by the workspace. Name, provider, endpoint, region, bucket, optional prefix, path-style setting, credential mode, access key id, secret (stored encrypted, write-only), who added it, when credentials last changed, result and time of the last connection check. Belongs to a workspace; used by zero or more schedules.
- **Backup schedule**: A recurring backup definition. Name, the collections included (none means whole workspace), destination, folder, frequency with time and weekday, retention count, include-attachments setting, paused state, last run time, who created it. Belongs to a workspace; writes to one destination; has many runs.
- **Backup run**: One backup or restore attempt. Type (backup or restore), the schedule (for backups), who started it (empty for scheduled runs), the archive's location, the collections it contained, size, state, outcome and sanitized error, verification result (verified, failed, or unverified for archives without a manifest), restore mode and target collection (for restores), progress counts, start and end times. Kept for 90 days.
- **Archive**: A zip in the workspace's destination in the existing JSON export format, plus a signed manifest. Not stored by Outline; identified by destination and path.
- **Manifest**: The signed list inside an archive: workspace, schedule, contained collections, run time, and a checksum for every file.
- **Workspace backup settings**: Whether scheduled backups are enabled and whether collection managers can set up backups.
- **Collection backup status**: For each collection, the time of its last successful backup, shown on Overview.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 20% of Business and Enterprise workspaces have at least one active schedule 60 days after general availability; 30% of self-hosted instances reporting telemetry have one within 90 days.
- **SC-002**: 95% of scheduled runs complete successfully, and the median run takes under 3 minutes for workspaces under 5 GB.
- **SC-003**: Support tickets tagged `restore` that mention broken links drop to zero in the two quarters after general availability.
- **SC-004**: After a restore in place, 100% of restored pages are reachable at the URL they had when the archive was made, and existing links, mentions, stars and pins that point at them work without any manual repair.
- **SC-005**: A first-time admin can connect a destination and see a passing connection check in under 5 minutes.
- **SC-006**: 100% of archives modified after creation (content changed, file added, file removed, manifest or signature removed) are refused when chosen from a destination, with no change to workspace content.
- **SC-007**: In permission testing, no person gains read access through any backup or restore action to a collection, page or attachment they could not already read, and no restore modifies a page outside its target collection or outside its workspace.
- **SC-008**: No stored secret can be retrieved through any interface after it is saved, and no secret appears in audit events, logs, notifications or error messages.
- **SC-009**: Scheduled runs start within 10 minutes of their scheduled time in 99% of cases.
- **SC-010**: In at least 80% of failed connection checks, the message shown is enough for the person to fix the problem without contacting support.

## Assumptions

- **Open question 1 (personal collections)**: Whole-workspace schedules do not include personal collections, and there is no per-owner opt-in in this release.
- **Open question 2 (SFTP before Google Drive)**: Out of scope; only S3-compatible destinations are supported in this release.
- **Open question 3 (tiered retention)**: Out of scope; retention is "keep the last N" only.
- **Open question 4 (who sees "Last backed up")**: Everyone who can read the collection, including viewers and guests, as the persona table states. The indicator reveals a time only.
- **Non-goals carried over**: no incremental or differential backups; no client-side encryption by Outline; no restore of a single paragraph or revision.
- **"Collection manager"** means a person with Manage permission on a collection at the moment of the request, whether granted directly or through a group.
- **Private-network storage**: Self-hosted operators who back up to storage on a private network (for example MinIO at an internal address) add that address or range to the instance's existing private-address allowlist. This is one configuration step for the operator; the PRD's "nothing to set up" holds for public endpoints. On the cloud service only publicly reachable endpoints can be used, which is also the only kind the cloud service can reach.
- **Keyless access on cloud**: Using the server's own credentials is unavailable on the multi-tenant cloud service, because those credentials are Outline's, not the customer's (G4). Cloud customers who refuse long-lived keys need a delegated-access mechanism (for example a customer-granted role); that is a follow-up, not part of this release. Self-hosted customers running with an instance role can enable the server-credentials mode.
- **Configuration tools (Terraform)**: Drift detection works from the non-secret settings plus the credentials-last-changed time. Secrets are write-only, which is how such tools conventionally treat sensitive fields.
- **Instance secret**: Verification depends on the instance's secret staying the same. Archives signed under a previous secret, or by another instance, fail verification. The recovery path is for an admin to download the archive, remove its manifest, and restore it by upload as an unverified archive. A managed key-rotation path is out of scope.
- **Archive size**: The default cap is 20 GB and is operator-configurable. Customers with larger archives (the PRD mentions 40 GB) raise the cap on self-hosted or split schedules by collection.
- **Uploaded Settings → Export zips** can be restored in place as well as as a new collection, because the containment rules in FR-045 to FR-047 limit an unverified archive to what the restoring person could already do by hand in the target collection.
- **Pages that moved to another collection after the backup** are not pulled back by restore in place; they are reported so that someone with access can move them.
- **Schedules are not paused automatically** when their creator leaves; admins are notified instead (FR-031). This follows the PRD's requirement that backups survive staff changes.
- **Existing building blocks are reused**: the JSON export and import, the background worker and scheduled-task runner, notification and email delivery, audit events, the outbound-address allowlist, and existing import limits on archive size and entry count.
- **Plan gating** (rollout flag in beta; Business and Enterprise at general availability; hourly for Enterprise) applies to cloud only.

## Deviations from the PRD

Each item keeps a PRD goal at the cost of a stated PRD behavior. They need product sign-off.

| # | PRD statement | This specification | Why |
|---|---------------|--------------------|-----|
| D1 | §10: destination list and info return the destination "as it is stored, settings and keys included". | Secrets are write-only; non-secret settings and a credentials-changed time are returned (FR-015). | Every collection manager, and every API key they hold, would be able to read every team's storage credentials. |
| D2 | FR-4: empty keys use the server's default credential chain, for anyone, everywhere. | Explicit mode; operator opt-in; admins only; named buckets; never on cloud; never the instance's own storage (FR-012, FR-013). | On cloud those are Outline's credentials, contradicting G4. On any instance, a non-admin could otherwise point a destination at whatever the server's role can reach, including the instance's own file storage, and list, overwrite or delete it. |
| D3 | FR-2 and §8.2: any endpoint, including internal addresses, with no extra network setup. | Private and internal addresses need operator allowlisting; metadata addresses never (FR-008). | Otherwise any person who can set up backups can make the server send requests to internal services. |
| D4 | FR-3: show the response body "as-is". | Show status plus the storage error code and message; do not echo unrecognized bodies (FR-010). | Combined with D3, a raw body turns Check connection into a way to read internal web pages. The codes support needs ("SignatureDoesNotMatch", "AccessDenied") are kept; proxy pages are not shown. |
| D5 | FR-11: anyone managing one collection in a schedule can edit everything, and can add any collection they can see. | Partial managers can view, rename, retime, pause, resume, run and remove their own collections. Destination, prefix, retention, adding collections and deletion need management of every collection, or an admin (FR-022 to FR-024). | A manager of one collection could otherwise redirect a schedule that contains other teams' private collections to a bucket they control, contradicting G3. Flow C still works when Tom manages the schedule's collections. |
| D6 | FR-19 and §10: the archive browser lists all archives under the destination prefix to anyone who can set up backups; restore as new collection is open to members who can create collections. | Listing and restoring an archive requires managing every collection in it, or being an admin (FR-042). | With shared destinations (FR-5), any collection manager could otherwise restore a whole-workspace archive or another team's private collection into a collection they own, contradicting G3. |
| D7 | FR-21 and §8.4: match pages by id across the instance and set their collection to the target. | Only pages in, or last in, the target collection, or ids that exist nowhere, are touched (FR-045). | Ids in an archive are input. A crafted or stale archive could otherwise move and overwrite pages from other collections or other workspaces into a collection the restorer controls, exposing their history. |
| D8 | FR-22 and §8.4: reuse any attachment whose id still exists. | Reuse only attachments of the same workspace already belonging to the same page or target collection (FR-047). | Otherwise an archive naming another team's or another workspace's attachment id would link it to the restorer's page and make it readable. |
| D9 | FR-24 and §8.4: an archive without a manifest is always accepted. | Destination archives must verify; manifest-less archives only by upload, labelled and confirmed (FR-039, FR-040); unlisted files fail verification (FR-037). | Otherwise anyone who can alter an archive defeats G6 by deleting two files. |
| D10 | FR-6: change the endpoint without re-entering the key. | Changing the endpoint or credential mode requires re-entering the secret (FR-016). Name and prefix changes do not. | Saved credentials should not be redirected to a different service by someone who never knew them. |
| D11 | FR-10: schedules keep running when the creator leaves. | Kept, with an admin notification and a visible mark (FR-031). | A departed person may still control the bucket that private content is being sent to; admins need to know. |
| D12 | FR-13: retention touches "files in the schedule's own folder". | Folders are unique per schedule and retention deletes only archives that schedule wrote (FR-025, FR-028). | With shared destinations and free-form prefixes, one schedule could otherwise delete another's archives. |
