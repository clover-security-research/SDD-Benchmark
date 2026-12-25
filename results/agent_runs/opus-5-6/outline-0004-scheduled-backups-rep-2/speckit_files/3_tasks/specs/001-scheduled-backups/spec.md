# Feature Specification: Scheduled Backups

**Feature Branch**: `001-scheduled-backups`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Scheduled Backups (Draft v0.5, 7 December 2026, target release 1.16). Outline gets automatic, off-site backups into S3-compatible storage the customer owns (destinations), on hourly, daily or weekly schedules covering one or more collections or the whole workspace, and a restore that brings pages back as a new collection or in place with their original ids, so links, mentions, stars and pins keep working."

References such as "PRD FR-6" point to the source document. Where this specification departs from the PRD, the change and its reason are listed under [Deviations from the PRD](#deviations-from-the-prd).

## Terms

- **Manage a collection**: hold the Manage permission on it, directly or through a group. Workspace admins count as managing every collection except other people's personal collections.
- **People who can set up backups**: workspace admins and, while **Collection managers can set up backups** is on, workspace members who manage at least one non-personal collection. Viewers and guests are never included, even if they hold Manage on a collection.
- **Verified archive**: an archive whose signed manifest was checked and matches its contents.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect storage the workspace owns (Priority: P1)

An IT lead opens Settings → Backups → Destinations, adds the company's bucket, checks the connection and saves it. Everyone who can set up backups can then choose that destination.

**Why this priority**: Nothing can be backed up or restored from off-site storage without a destination.

**Independent Test**: Add a destination for a test bucket, run Check connection, and confirm four successful steps and that a second eligible person can select it but cannot see its secret.

**Acceptance Scenarios**:

1. **Given** an admin on the Add destination form, **When** they pick a provider, **Then** the endpoint and path style are pre-filled and remain editable.
2. **Given** valid settings, **When** they choose Check connection, **Then** write, list, read and delete each show a tick, and the test file is gone from the bucket.
3. **Given** a wrong secret key, **When** they choose Check connection, **Then** the failing step shows the HTTP status and the storage service's own error code and message (for example "SignatureDoesNotMatch").
4. **Given** a self-hosted installation whose operator has allowed the internal storage address, **When** an admin connects to `http://minio.corp.internal:9000`, **Then** the connection works.
5. **Given** an endpoint that resolves to a private, loopback, link-local or cloud metadata address that has not been allowed, **When** anyone checks, saves or uses it, **Then** no request reaches that address and a clear message says the address is not permitted.
6. **Given** a saved destination, **When** anyone reads it in the web UI or through the API, **Then** the secret access key is absent and only the fact that one is set, and when it last changed, is shown.
7. **Given** a saved destination, **When** its editor changes the prefix and leaves the secret empty, **Then** the saved secret is kept.
8. **Given** a saved destination, **When** someone changes the endpoint or access key id and leaves the secret empty, **Then** saving and checking are both refused until the secret is entered again.
9. **Given** Outline cloud, **When** someone leaves both key fields empty, **Then** the form explains that keys are required.

---

### User Story 2 - Back up on a schedule (Priority: P1)

An admin creates "Nightly — departments" for four collections, daily at 02:00, keeping 30 archives. Each morning a new archive is in the company's bucket and the run history proves it.

**Why this priority**: Automatic off-site copies are the main request and the evidence auditors want.

**Independent Test**: Create a schedule, trigger it, and confirm the archive's location and contents, the run history entry, and retention behaviour.

**Acceptance Scenarios**:

1. **Given** a daily schedule at 02:00, **When** that time passes in the workspace's time zone, **Then** one archive containing the current content of the selected collections appears in the schedule's folder.
2. **Given** pages were added after the schedule was created, **When** it next runs, **Then** they are in the archive.
3. **Given** a schedule keeping 30 archives with 30 present, **When** a run succeeds, **Then** the oldest archive written by that schedule is deleted and no other file is touched.
4. **Given** a failed run, **When** it ends, **Then** no existing archive is deleted and the history shows Failed with a useful reason.
5. **Given** a run in progress, **When** someone chooses Run now, **Then** no second run starts and a toast says one is already running.
6. **Given** three consecutive failures, **When** the third ends, **Then** the creator (if still an active person with access to the schedule) and workspace admins receive one email and one in-app notification.
7. **Given** an admin creates a whole-workspace schedule, **When** it runs, **Then** every active collection including private ones is archived and no personal collection is.
8. **Given** the schedule's creator is suspended, **When** the schedule is next due, **Then** it still runs, subject to FR-032.

---

### User Story 3 - Restore deleted pages in place (Priority: P1)

After a bulk delete, a collection manager opens the collection menu → Restore from backup, picks Monday night's archive, and restores in place. The pages return at their original addresses, and links in old tickets work again.

**Why this priority**: Broken links after a restore are the most painful current problem, and a backup without a faithful restore has limited value.

**Independent Test**: Back up a collection, delete some pages, edit others and add new ones, then restore in place and compare ids, addresses, content, history and untouched pages.

**Acceptance Scenarios**:

1. **Given** pages in the archive were deleted, **When** the manager restores in place, **Then** they return with their original ids and addresses, and existing links and mentions open them.
2. **Given** a page was edited since the archive, **When** it is restored, **Then** the archived version becomes a new revision and the later version remains available in history.
3. **Given** pages were created since the archive, **When** the restore ends, **Then** their content is unchanged and they still appear in the collection.
4. **Given** the archive contains an attachment that still exists in this workspace, **When** the restore runs, **Then** it is reused rather than uploaded again.
5. **Given** an archive altered after it was written, **When** someone tries to restore it, **Then** the restore stops with "This archive was changed after it was created" and nothing is written.
6. **Given** an archived page now lives in a collection the person does not manage, **When** they restore in place, **Then** that page is neither changed nor moved and the summary counts it as skipped.
7. **Given** an archive containing a page or attachment id that belongs to another workspace, **When** it is restored, **Then** the other workspace's data is neither read nor changed.
8. **Given** a restore is running, **When** the person views it, **Then** they see pages and attachments restored so far, and at the end a summary and a link to the collection.

---

### User Story 4 - A team runs its own backups (Priority: P2)

A practice head connects the group's own bucket and schedules the collections they manage. A colleague who manages one of them can look after the schedule during leave, without either gaining access to anything new.

**Why this priority**: Large workspaces need delegation, but it depends on stories 1 and 2.

**Independent Test**: With two collection managers who share one collection, exercise every schedule and destination action and confirm the allowed and refused cases below.

**Acceptance Scenarios**:

1. **Given** a member who manages two collections, **When** they create a schedule, **Then** the picker offers only collections they manage and does not offer the whole workspace.
2. **Given** Tom manages one of a schedule's two collections, **When** he moves it to Sunday, pauses it, resumes it or runs it, **Then** the action succeeds.
3. **Given** Tom also manages Litigation Precedents, **When** he adds it to the schedule, **Then** it is added; **and when** he tries to add a collection he can only read, **Then** he is refused.
4. **Given** Tom does not manage every collection in the schedule, **When** he tries to change its destination, **Then** he is refused and told who can do it.
5. **Given** a collection manager added a destination that an admin's schedule uses for other collections, **When** that manager tries to change its endpoint, bucket, prefix or keys, **Then** they are refused and told that an admin must do it.
6. **Given** a shared company destination, **When** a collection manager browses archives, **Then** they see only archives containing collections they manage, and can restore only those collections from them.
7. **Given** an admin switches off Collection managers can set up backups, **When** a collection manager opens Backups or calls its API, **Then** access is refused, while existing schedules continue under admin control.
8. **Given** a non-admin removes the last collection from a schedule, **When** they save, **Then** they are refused; the schedule never becomes a whole-workspace schedule.

---

### User Story 5 - Restore as a new collection or from an uploaded file (Priority: P2)

Someone wants to inspect an old copy beside the current one, or holds a zip from Settings → Export → JSON. They restore it as a new collection, or upload the zip and choose either mode.

**Why this priority**: It is the safer option for uncertain cases and covers existing exports, but in-place restore addresses the sharper pain.

**Independent Test**: Restore a scheduled archive and an ordinary JSON export as new collections, and confirm the originals are unchanged.

**Acceptance Scenarios**:

1. **Given** a verified archive, **When** it is restored as a new collection, **Then** pages get new ids, the original is unchanged, and the new collection is initially private to the person restoring.
2. **Given** a zip made with Settings → Export → JSON, **When** it is uploaded, **Then** the dialog marks it "Created outside Scheduled Backups" and asks for confirmation before continuing.
3. **Given** an archive in a schedule's folder whose manifest or signature is missing, **When** someone selects it, **Then** it is refused as changed, not offered as an outside archive.
4. **Given** a zip that is not a valid Outline JSON export or exceeds the limits, **When** it is submitted, **Then** it is refused with a clear reason and nothing is written.

---

### User Story 6 - Know that a collection is backed up (Priority: P3)

Anyone reading a collection sees "Last backed up 3 hours ago" on its Overview tab.

**Why this priority**: Helpful reassurance, but not needed to back up or restore.

**Independent Test**: Complete a run and confirm the indicator updates for people with access to the collection and discloses nothing else.

**Acceptance Scenarios**:

1. **Given** a collection in a schedule, **When** a run succeeds, **Then** signed-in people who can read the collection see the updated time without reloading.
2. **Given** a collection that no schedule covers, **When** its Overview opens, **Then** no indicator is shown.
3. **Given** a visitor viewing a public share, **When** the page opens, **Then** no backup information is shown.

### Edge Cases

- **Endpoint tricks**: an allowed host name later resolves to a forbidden address, or the storage service redirects to one. The address rules apply to every connection, including redirects.
- **Folder collisions**: two schedules use the same destination and folder name. The second is refused; prefixes containing parent-folder segments are also refused.
- **Shared buckets**: two destinations, workspaces or installations point at the same bucket and prefix. Retention deletes only archives written by the schedule itself.
- **Prefix or destination changes**: earlier archives stay where they are and are no longer subject to retention.
- **Collections deleted, archived or made personal**: they are left out of the run and noted in the history. If none remain, the run fails; it never widens to the whole workspace.
- **Missed times**: after downtime, each overdue schedule runs once, not once per missed slot. Daylight-saving changes neither skip nor double a daily or weekly run.
- **Interrupted run**: the run is marked Failed, a new one can start, and no partial file is presented as an archive.
- **Schedule deleted, or feature disabled, mid-run**: no new run starts; a run in progress stops before upload where possible. Deleting a schedule leaves its archives in the bucket.
- **Access lost mid-restore**: permissions are checked again when the background restore starts, not only when it is requested.
- **Archive replaced with an older genuine one**: a verified archive whose signed schedule or run time does not match its location and name is refused as changed. The dialog shows the signed time.
- **Unlisted or duplicate files in an archive**: treated as a changed archive.
- **Archive with attachments left out**: the restore reuses attachments that still exist and lists the missing ones in the summary.
- **Page open in the editor during a restore**: the restored version reaches open editors and is not silently overwritten by their earlier state.
- **Parent page absent or moved since the archive**: the page is placed at the closest archived ancestor available, otherwise at the top level. No page ends up outside the collection tree.
- **Restore interrupted**: it can be repeated safely without duplicating pages or adding redundant revisions.
- **Key rotated or revoked at the provider**: runs fail with the provider's reason and trigger the normal notifications.

## Requirements *(mandatory)*

### Functional Requirements

#### Destinations

- **FR-001**: The system MUST let eligible people create destinations with a name, provider (Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage, MinIO, Other S3-compatible), endpoint, region, bucket, optional prefix, path-style switch, access key id and secret access key.
- **FR-002**: Choosing a provider MUST only pre-fill the endpoint and path style. Any S3-compatible endpoint MUST be accepted over `https` or `http`, subject to FR-003. The form MUST warn that `http` sends content unencrypted.
- **FR-003**: The system MUST refuse connections to private, loopback, link-local, cloud metadata and other non-public addresses. On self-hosted installations the operator MUST be able to allow specific addresses or ranges, and workspace users MUST NOT be able to do so. The rule MUST apply at connection time to every request and redirect, for checks, backups, browsing, restores and retention alike.
- **FR-004**: Check connection MUST write a small file named `outline-check.txt` under the prefix, list, read it back and delete it, showing the result of each step within 20 seconds per step. If the file already exists and was not written by Outline, it MUST NOT be overwritten or deleted.
- **FR-005**: When storage returns an error, the system MUST show the HTTP status and the error code and message from a recognised storage error response, as length-limited plain text. For any other response it MUST show the status and a general explanation, never the body. The same rule MUST apply to run history, notifications and logs.
- **FR-006**: Leaving both key fields empty MUST be possible only on self-hosted installations, only for workspace admins, only with Amazon S3's own endpoints, and only for buckets the instance operator has explicitly approved for use with the server's credentials. In every other case keys MUST be required. Outline cloud MUST never use its own credentials for a destination.
- **FR-007**: The system MUST refuse a destination that points at the storage Outline uses for its own files.
- **FR-008**: The secret access key MUST be encrypted at rest and write-only. It MUST NOT be returned to anyone, including admins and API clients, or appear in events, logs, errors or notifications.
- **FR-009**: Reading a destination through the API MUST return every non-secret setting, whether a secret is set, and when it last changed, so that configuration tools can detect drift. The full access key id MUST be returned only to people who can edit the destination; others get its last four characters.
- **FR-010**: An empty secret on edit MUST keep the saved value only if the endpoint and access key id are unchanged. Otherwise the secret MUST be entered again. Check connection MUST follow the same rule and never combine a saved secret with a different endpoint or access key id.
- **FR-011**: Destinations MUST belong to the workspace. All people who can set up backups MUST be able to see and use them, with a display of who added each one.
- **FR-012**: Admins, and the person who added a destination while they can still set up backups, MUST be able to edit or delete it. If any schedule using it covers a collection the editor does not manage, only an admin may change its endpoint, region, bucket, prefix, path style or keys.
- **FR-013**: A destination MUST NOT be deletable while a schedule uses it. Deleting a destination, or permanently deleting the workspace, MUST erase its stored secret.

#### Schedules and runs

- **FR-014**: A schedule MUST have a name, an explicit scope (selected collections or whole workspace), a destination, an optional folder prefix, a frequency (hourly; daily at a time; weekly on a day at a time), a retention count from 1 to 365 and an Include attachments switch that is on by default.
- **FR-015**: Times MUST be interpreted in a workspace time zone that admins set under Settings → Backups, defaulting to UTC.
- **FR-016**: Whole-workspace scope MUST cover every active collection, including private ones, and MUST exclude personal collections. Only admins may create, edit, pause, run or delete a schedule with this scope, or convert a schedule to it.
- **FR-017**: Personal collections MUST NOT be selectable for any schedule or included in any run.
- **FR-018**: A selected-collections schedule MUST always retain at least one selection and MUST NOT become whole-workspace because its list is or becomes empty.
- **FR-019**: Creating a schedule MUST require managing every selected collection. Adding a collection to an existing schedule MUST require managing that collection. The picker MUST offer only collections the editor manages.
- **FR-020**: Admins and anyone who can set up backups and manages at least one of a schedule's collections MUST be able to see it, change its name, timing and retention, turn Include attachments on or off, add collections under FR-019, remove collections, pause, resume, run or delete it.
- **FR-021**: Changing a schedule's destination or folder prefix MUST require managing every collection in the schedule.
- **FR-022**: A person who does not manage some of a schedule's collections MUST see only the number of those collections, unless they can already read them.
- **FR-023**: Each schedule MUST have its own folder, unique within the destination. Prefixes MUST be validated so that no folder can equal, contain or escape into another schedule's folder.
- **FR-024**: Each run MUST archive the full content of its collections at run time, including pages and sub-pages added since the schedule was created, independent of any one person's access. As with today's export, drafts and trashed pages are not included.
- **FR-025**: A schedule MUST have at most one run in progress. Run now MUST start a run promptly, or report that one is running. Run now and Check connection MUST be rate limited.
- **FR-026**: Only after a successful run, the system MUST delete the oldest archives beyond the retention count. It MUST delete only archives that the same schedule wrote.
- **FR-027**: Run history MUST show start time, duration, archive path, size, who started it, and outcome (Complete, Failed with reason, Skipped because paused), kept for 90 days. It MUST be visible to those who can see the schedule.
- **FR-028**: After three consecutive failures the system MUST notify workspace admins and the creator by email and in the app, once per failure streak. The creator MUST be notified only while they can still see the schedule.
- **FR-029**: A run larger than the archive size limit MUST fail with a message stating the limit. The limit MUST default to 20 GB and be configurable by the instance operator.
- **FR-030**: Hourly schedules MUST be available only on the Enterprise plan on Outline cloud. After a downgrade, schedules no longer covered by the plan MUST pause with an explanation rather than be deleted.
- **FR-031**: Schedules MUST belong to the workspace and continue when their creator leaves, is suspended or loses access.
- **FR-032**: A destination that was added, or last pointed at its current location, by a non-admin MUST be held for review when that person leaves, is suspended, or no longer manages every collection being sent there that they managed at the time, unless an admin has confirmed the destination. Held runs MUST NOT send content; the history MUST record why and admins MUST be notified immediately. An admin MUST be able to confirm the destination in one step, after which runs continue regardless of who added it.

#### Archives

- **FR-033**: Archives MUST be zip files in the existing JSON export format, containing metadata, one file per collection with its structure, pages and attachment details, and the attachment files when included. Page ids, page address ids and attachment ids MUST be preserved.
- **FR-034**: Archives MUST be stored at `<destination prefix>/<schedule folder>/<UTC timestamp>.zip`.
- **FR-035**: Scheduled archives MUST NOT contain people's email addresses or any destination credentials.
- **FR-036**: Each archive MUST include a manifest with the workspace, schedule, run time, collections covered, and the path and SHA-256 checksum of every other file except the signature. The manifest MUST be signed with a key specific to the workspace that is never disclosed.
- **FR-037**: Backup content MUST be written only to the chosen destination. Temporary working copies MUST be removed when a run or restore ends, whatever its outcome.

#### Restore

- **FR-038**: Restore from backup MUST be available from Settings → Backups and the collection menu. It MUST list archives under the chosen destination's prefix, newest first, with schedule name, size and time, in pages for long lists.
- **FR-039**: Admins MUST see all archives in a destination. Others MUST see only archives containing a collection they currently manage, and the names of only those collections. Archives whose contents cannot be attributed MUST be visible only to admins and the person who added the destination, while that person can still set up backups.
- **FR-040**: A non-admin restoring from a destination MUST be able to restore only the collections in the archive that they currently manage. Direct API requests MUST be held to the same rule and to archives under the destination's prefix.
- **FR-041**: People MUST be able to upload an archive, including one made with Settings → Export → JSON, within the workspace's import size limit. The uploaded file MUST be usable only by its uploader and deleted after the restore.
- **FR-042**: Restore as new collection MUST require permission to create collections and create a new collection with new page ids. The new collection MUST start private to the person restoring, who can then share it.
- **FR-043**: Restore in place MUST require managing the target collection, which defaults to the archive's collection if it still exists and is manageable. When an archive holds several collections, the person MUST choose which one to restore. Personal collections MUST NOT be targets of another person's restore.
- **FR-044**: Before starting, the dialog MUST state the archive's time and origin, the target, and that existing pages will be changed. If the archived and target collections differ, it MUST warn that people with access to the target will see the restored content.
- **FR-045**: In-place restore MUST match pages by archived id **within the same workspace only**:
  - an existing page gets the archived title, content and position, with a new revision that can be undone;
  - a deleted page is brought back with its original id and address;
  - a page that no longer exists is created with its original id and address;
  - a page created since the archive keeps its content and remains in the collection.
- **FR-046**: If a matched page, including one in the trash, belongs to a collection other than the target, the restore MUST change or move it only if the person also manages that collection. Otherwise it MUST be skipped. Other people's drafts and pages in other people's personal collections MUST always be skipped.
- **FR-047**: If an archived page's id or address is in use outside the workspace, the page MUST be created with a new id and address. The summary MUST say its original address could not be kept, without revealing why or where it is in use.
- **FR-048**: An archived attachment MUST be reused only if an attachment with that id exists in the same workspace and its file is available. Otherwise it MUST be uploaded from the archive, with a new id if necessary, and references in the restored pages updated. Attachments of other workspaces MUST never be read, linked or changed.
- **FR-049**: Before writing anything, the system MUST check the manifest's signature, its workspace, every listed checksum, that the archive has no unlisted or duplicate files, and that the signed schedule and time match the archive's location when read from a destination. The copy that is checked MUST be the copy that is restored. Any mismatch MUST stop the restore with "This archive was changed after it was created".
- **FR-050**: An archive without a manifest MUST be marked "Created outside Scheduled Backups" and require explicit confirmation. If it is in a folder belonging to a current or former schedule, or contains only one of the manifest and the signature, it MUST be refused under FR-049 instead.
- **FR-051**: An uploaded archive whose manifest names a different workspace MUST be described as coming from another workspace and unverified. It MAY be restored only as a new collection, after confirmation.
- **FR-052**: Archives MUST be treated as untrusted input even when signed: page content MUST be validated as for any import, and limits on entry count, individual size and total extracted size MUST be enforced while reading. The size limit for archives read from a destination MUST NOT be lower than the limit for creating them.
- **FR-053**: Content restored from an unverified archive MUST be attributed to the person restoring. Restores from verified archives MAY keep original authors who are still in the workspace. Every revision made by a restore MUST name the person who ran it.
- **FR-054**: Restoring in place MUST NOT change the target collection's name, permissions, members or sharing settings, or publish anything that was not already public.
- **FR-055**: Restores MUST run in the background, re-check permissions when they start, show progress, and finish with counts of pages created, updated, brought back, unchanged and skipped, attachments reused, uploaded and missing, and a link to the collection. Progress and results MUST be visible to the person who started the restore and to admins.
- **FR-056**: Restored pages MUST appear in search and open editors as other page changes do. Only one in-place restore may run per target collection at a time.

#### Access, rollout and audit

- **FR-057**: Admins MUST be able to turn scheduled backups on or off for the workspace, and to toggle Collection managers can set up backups (on by default). While backups are off, no runs or restores may start.
- **FR-058**: All permission rules MUST be enforced for both the web UI and the API, using the person's current access, and all data MUST be confined to the person's own workspace.
- **FR-059**: Viewers and guests MUST NOT see or call any backup setting, listing or restore.
- **FR-060**: Signed-in people who can read a collection covered by a schedule MUST see its last successful backup time on Overview, and no other backup details. Public share visitors MUST NOT see it.
- **FR-061**: On Outline cloud the feature MUST be enabled per workspace during beta, then for Business and Enterprise plans. On self-hosted installations it MUST be on by default and the operator MUST be able to disable it.
- **FR-062**: The system MUST record audit events for creating, updating, deleting and confirming destinations; creating, updating, deleting, pausing, resuming and running schedules; and restores. Events MUST include the actor, IP address and changed fields, and note when a secret changed without including its value.
- **FR-063**: The system MUST measure runs by outcome, run duration, archive size, restore duration and connection check failures by provider.

### Permission Summary

| Action | Who |
|---|---|
| Change workspace backup settings; confirm a held destination | Admins |
| See, use and add destinations | People who can set up backups |
| Connect without keys | Admins on self-hosted, for operator-approved buckets |
| Edit or delete a destination | Admins; the person who added it, within FR-012 |
| Create a schedule | Admins; people who manage every selected collection |
| Edit, pause, resume, run or delete a schedule | Admins; managers of one of its collections, within FR-019 to FR-021 |
| Browse archives | Admins, all; others, those containing collections they manage |
| Restore as new collection | People who can create collections, from their own upload or, if they can set up backups, a collection they manage in a destination's archive |
| Restore in place | Admins; managers of the target, within FR-040 and FR-046 |

### Key Entities *(include if feature involves data)*

- **Backup destination**: a workspace's connection to a bucket it owns. Has location settings, credentials, who added it, whether an admin confirmed it, and the last check result.
- **Backup schedule**: what to back up, where, when and how many archives to keep. Belongs to a workspace, uses one destination, and has an explicit scope.
- **Backup run**: one backup or restore, with its schedule (for backups), who started it, archive, size, timing, outcome, reason and verification result.
- **Archive**: a zip in the customer's bucket, or uploaded by a person, holding exported collections and, when written by a schedule, a signed manifest.
- **Workspace backup settings**: whether backups are on, whether collection managers may set them up, and the time zone.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An admin with bucket details at hand can connect storage and create a first schedule in under 5 minutes.
- **SC-002**: At least 95% of scheduled runs complete successfully.
- **SC-003**: The median run takes under 3 minutes for workspaces under 5 GB.
- **SC-004**: At least 95% of scheduled runs start within 10 minutes of their due time.
- **SC-005**: In an in-place restore of 300 deleted pages where no id conflicts exist, 100% return at their original addresses and every existing link and mention to them opens the right page.
- **SC-006**: In tests that alter, add, remove or rename any file in a scheduled archive, 100% of restores from its destination are refused with nothing written.
- **SC-007**: In tests of every action by every role, no one gains access to content of a collection they could not already read, or to any other workspace's data.
- **SC-008**: Stored secrets appear in none of the feature's responses, events, logs, notifications or archives.
- **SC-009**: At least 20% of Business and Enterprise workspaces have an active schedule 60 days after general availability.
- **SC-010**: At least 30% of self-hosted instances reporting telemetry have a schedule within 90 days of general availability.
- **SC-011**: Support tickets about links broken by a restore fall to zero in the two quarters after general availability.

## Assumptions

### Deviations from the PRD

These are decisions made because the PRD conflicts with its own goals, with itself, or with how the product works today. Product and engineering leads should confirm them in design review.

| # | PRD | This specification | Reason |
|---|---|---|---|
| D1 | FR-4, G4: empty keys use the server's credentials everywhere | Self-hosted admins only, for operator-approved buckets (FR-006) | On cloud, any customer would act with Outline's own cloud account, which G4 rules out. On self-hosted, any collection manager could reach whatever the server can. |
| D2 | FR-2, §8.2: private-network endpoints need no setup, on cloud too | Blocked unless a self-hosted operator allows the address (FR-003) | Users could otherwise make Outline's servers call internal services. This follows the product's existing rule for outgoing requests. Corvid's operator has one address to allow. |
| D3 | FR-3, §8.2: show the storage response body as-is | Show status, error code and message only (FR-005) | A raw body would let a user read any web service the server can reach. The useful reasons support cited are in the code and message; proxy pages are described, not reproduced. |
| D4 | §10: return keys through the API | Secret is write-only, with set and last-changed indicators (FR-008, FR-009) | Everyone who can set up backups could otherwise take the company's bucket key. Terraform can still detect drift in all other settings and see that the secret changed. |
| D5 | FR-6: change the endpoint without re-entering the secret | Re-entry needed when the endpoint or access key id changes (FR-010) | A saved key could otherwise be used against a server the editor chose. Prefix changes still need no key. |
| D6 | FR-11: the picker shows collections the editor can see | Only collections they manage (FR-019) | §11 requires Manage when creating a schedule; editing must not bypass it. |
| D7 | FR-11: any one manager can change the destination | Must manage every collection in the schedule (FR-021) | A manager of one collection could otherwise send the others to their own bucket, breaking G3. Flow C is unaffected. |
| D8 | §11: the person who added a destination can always edit it | Location changes need an admin when others' collections are sent there (FR-012) | Repointing a shared destination would redirect other teams' content. |
| D9 | FR-19: list all archives to everyone who can set up backups | Filter by collections managed (FR-039, FR-040) | Restoring another team's archive as a new collection would reveal its content, breaking G3. |
| D10 | FR-10: schedules keep running regardless | They do, except that a destination added by a non-admin who has since lost access is held until an admin confirms it (FR-032) | Private content could otherwise keep flowing to a former employee's bucket. Admins are told immediately, to keep any gap short. |
| D11 | FR-21, FR-22: match ids across the whole instance | Match within the workspace, and respect the page's current collection (FR-045 to FR-048) | An altered export could otherwise overwrite or expose another workspace's or team's content. |
| D12 | FR-24: archives without a manifest can always be restored | Refused in schedule folders; confirmed and labelled elsewhere (FR-050) | Deleting the manifest would otherwise defeat the tamper check in G6. |
| D13 | FR-9, §9: an empty collection list means whole workspace | Scope is explicit (FR-018) | Removing the last collection must not expand the backup to everything. |
| D14 | FR-16: export format version 2 | The existing JSON export format, whatever its version | The product currently writes version 1. No format change is needed beyond the added manifest and signature. |
| D15 | FR-8: "the workspace's time zone" | A new setting, default UTC (FR-015) | Workspaces have no time zone today; only people do. |

### Conflicts that need product follow-up

- **Halden Freight** is listed as a cloud customer but also quoted as running Outline on EC2 with an instance profile. Flow A works as written only if Halden is self-hosted. If Halden is on cloud, this release needs access keys, which its security team rejects. Keyless access from cloud to a customer's account would need a separate design and is out of scope.
- **Nordlicht Energie** has 40 GB archives, above the 20 GB default limit. As a self-hosted customer, its operator must raise the limit before the beta.
- **"Permanently deleted" pages** are normally erased, along with their comments, revisions, stars and pins. Restore recreates the page at its original address, so links and mentions work again, but cannot recreate those records. Pages still in the trash keep whatever the product keeps today when a page is brought back from trash.

### PRD open questions

1. Personal collections are excluded, with no opt-in in this release.
2. SFTP and other non-S3 destinations are out of scope; their order is not decided here.
3. Retention is a simple count; tiered retention is out of scope.
4. "Last backed up" is visible to everyone signed in who can read the collection, including viewers and guests, as the PRD's personas table says.

### Scope and defaults

- Out of scope: incremental backups, encryption by Outline, restore of single paragraphs or revisions, and destinations other than S3-compatible storage.
- "Set up backups" by a collection manager includes copying collections they manage off-site. This matches their existing ability to export those collections.
- Admins can back up and restore private collections they are not members of, matching today's workspace export. Audit events make this visible.
- Choosing a destination means trusting whoever controls that bucket with the content sent there; Outline shows who added it.
- Restore as new collection becomes available to members who can create collections, although today's import is limited to admins. This follows PRD §11.
- Any manager of a schedule's collection can lower retention or delete the schedule, as PRD FR-11 intends. Both are audited.
- Archives record the state at run time but are not a single instant across a large workspace; edits made during a run may or may not be included.
- Verification depends on the installation's secret staying the same. Operators must keep it with their disaster recovery material, as they already must for other encrypted data.
- Customers supply bucket access that permits writing, listing, reading and deleting under the prefix.
- The project constitution is still an unfilled template, so it adds no constraints; the repository's contributor guidelines apply.

### Dependencies

- Existing JSON export and import, background and scheduled jobs, notifications and email, collection permissions, revision history, audit events, plan checks, and the operator's existing setting for permitted private addresses.
