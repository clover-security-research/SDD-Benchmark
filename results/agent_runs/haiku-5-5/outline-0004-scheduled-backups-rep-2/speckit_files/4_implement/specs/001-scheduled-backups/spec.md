# Feature Specification: Scheduled Backups

**Feature Branch**: `001-scheduled-backups` (directory name; the working checkout is detached)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Scheduled Backups' (Draft v0.5, 7 December 2026): automatic off-site backups of workspace content into storage the customer owns, and a restore that keeps original page identifiers so links, mentions, stars and pins keep working."

## User Scenarios & Testing *(mandatory)*

<!--
  User stories are ordered by priority. Each one is a standalone slice that can be
  tested and demonstrated on its own.
-->

### User Story 1 - Connect customer-owned storage as a backup destination (Priority: P1)

A workspace admin (or a collection manager, while the workspace allows it) connects an S3-compatible bucket that the organization owns, such as Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage in interoperability mode, or a self-hosted MinIO on a private network. Before saving, the person runs a connection check that writes, lists, reads back and deletes a small test file, and sees either four passing steps or the exact error the storage service returned. When the server already has access to the bucket through its own default credentials, no access key has to be entered.

**Why this priority**: Nothing else in the feature works without a destination. It is also the first thing design partners need in order to satisfy auditors and to test private-network storage.

**Independent Test**: Add a destination pointing at a test bucket, run the connection check, and confirm each step reports its result and the destination appears in the picker for other eligible people in the workspace.

**Acceptance Scenarios**:

1. **Given** an admin on the Backups settings page, **When** they choose a provider, the endpoint and path-style setting are pre-filled, and the admin can still edit the endpoint.
2. **Given** a destination form with valid settings and no access key, **When** the admin runs the connection check and the server's default credentials work, **Then** all four steps (write test file, list prefix, read test file back, delete test file) show a pass.
3. **Given** a destination whose storage rejects the request, **When** the connection check runs, **Then** the failing step shows the HTTP status and the storage service's response body unchanged.
4. **Given** an endpoint using plain `http` on a private network address, **When** the admin saves it, **Then** the save succeeds and the form warns that credentials sent to it are not encrypted in transit.
5. **Given** a saved destination, **When** an eligible person edits only its prefix and leaves the secret key field empty, **Then** the saved secret is kept and the connection check still passes.
6. **Given** a destination used by at least one schedule, **When** someone tries to delete it, **Then** deletion is refused and the message names the schedules that use it.

---

### User Story 2 - Schedule automatic backups of collections or the whole workspace (Priority: P1)

A workspace admin, or a collection manager for the collections they manage, creates a named schedule that backs up one or more collections (or the whole workspace, for admins only) to a destination, at an hourly, daily or weekly time in the workspace's time zone, keeping the most recent N archives. The schedule runs without anyone clicking anything, its archives are written to a folder the schedule owns, and the run history shows the outcome of each run.

**Why this priority**: This is the core value: a current off-site copy that exists without manual effort. Auditors and the IT lead in Flow B need it daily.

**Independent Test**: Create a daily schedule for one test collection with a retention of 2, trigger a run with "Run now", and confirm an archive appears in the destination under the schedule's folder with a matching run-history entry; then trigger two more runs and confirm only the two newest archives remain.

**Acceptance Scenarios**:

1. **Given** a schedule for collections A and B to a destination, **When** its time arrives, **Then** a complete archive of A and B is written to the schedule's folder and a run is recorded as Complete with its path, size and duration.
2. **Given** a schedule with "Include attachments" on (the default), **When** it runs, **Then** the archive contains the attachment files as well as the pages.
3. **Given** a schedule with retention 2 and two older archives in its folder, **When** a run succeeds, **Then** the oldest archives beyond the count are removed and no file outside the schedule's folder is touched.
4. **Given** a schedule that is running, **When** someone presses "Run now" again, **Then** no second run starts and the person sees a notice that a run is already in progress.
5. **Given** a paused schedule whose time arrives, **When** the scheduler checks it, **Then** no archive is written and the run history shows "Skipped because paused".
6. **Given** a page or sub-page added to a selected collection after the schedule was created, **When** the next run happens, **Then** that page is in the archive.
7. **Given** a whole-workspace schedule created by an admin, **When** it runs, **Then** every collection the workspace has, including private collections, is included, and personal collections are not.

---

### User Story 3 - Restore a backup as a new collection (Priority: P2)

A person who can create collections picks an archive from a destination (listed newest first with schedule name, size and time) or uploads an archive file they downloaded, including one made with Settings → Export → JSON, and restores it as a new collection. The restore runs in the background and ends with a summary and a link to the new collection. Before anything is written, the archive's integrity is checked.

**Why this priority**: It gives people a way out of data loss without touching existing content, and it reuses the import pipeline that already exists. It is less valuable than in-place restore because the new pages get new identifiers.

**Independent Test**: Export a test collection to a destination, delete the collection, restore the archive as a new collection, and confirm the pages and attachments appear with the same content but in a new collection.

**Acceptance Scenarios**:

1. **Given** a destination with several archives, **When** the person opens the restore browser, **Then** archives appear newest first with schedule name, size and time.
2. **Given** a zip downloaded from Settings → Export → JSON, **When** the person uploads it and chooses "Restore as new collection", **Then** the collection is created with its pages and attachments and the dialog labels the archive "Created outside Scheduled Backups".
3. **Given** a restore in progress, **When** the person views it, **Then** progress shows pages restored and attachments restored, and at completion a summary and a link to the collection appear.
4. **Given** an archive whose contents were changed after it was written, **When** restore starts, **Then** it stops with "This archive was changed after it was created" and nothing is created or changed in Outline.

---

### User Story 4 - Restore in place after a bulk delete without breaking links (Priority: P2)

A collection manager restores an archive into an existing collection, typically after pages were deleted or changed by mistake. Pages keep their original identifiers and web addresses, so links, mentions, stars and pins that point to them work again. Pages that still exist are updated to the archived version as a new revision, which can be undone page by page. Pages created after the archive was made are left alone.

**Why this priority**: This is the fix for the most painful support cases (11 of 58 tickets; the Nordlicht incident). It depends on destinations, schedules and the restore flow above.

**Independent Test**: Create a collection with pages, back it up, bulk-delete some pages and edit others, add a new page, then restore in place from that backup and confirm the deleted pages return with their original addresses, edited pages return to their archived content with a new revision, and the new page is untouched.

**Acceptance Scenarios**:

1. **Given** pages that were permanently or soft deleted since the archive was made, **When** the restore in place runs, **Then** each returns with its original identifier and web address and is listed in the summary.
2. **Given** a page that still exists and was edited since the archive, **When** the restore runs, **Then** the page's title, content and position in the target collection match the archive, and a new revision is created so the previous version can be restored from history.
3. **Given** a page created after the archive was written, **When** the restore runs, **Then** that page is unchanged.
4. **Given** a page from the archive that now lives in a collection the restoring person cannot manage, **When** the restore runs, **Then** that page is not moved or changed and is listed in the summary as skipped.
5. **Given** an archive attachment whose identifier still exists in the workspace, **When** the restore runs, **Then** the existing attachment is linked to the restored page and its file is not uploaded again.
6. **Given** an attachment whose identifier no longer exists, **When** the restore runs, **Then** the attachment file is uploaded from the archive and the page content refers to the new copy.
7. **Given** a restore in place completes, **When** collaborators have the restored pages open, **Then** they see the restored content through the normal live update path, and search reflects the restored content.

---

### User Story 5 - Shared, practice-group ownership of schedules (Priority: P2)

Collection managers can each look after schedules that cover the collections they manage, and schedules keep running when the person who created them leaves the workspace. Several teams can share one destination, each writing into its own folder.

**Why this priority**: Marlow & Finch and Nordlicht run collections team by team; without shared ownership, IT becomes the bottleneck the PRD describes.

**Independent Test**: As person A, create a schedule covering collections X and Y; as person B, who manages only X, edit its time and add collection Z (which B manages); then remove person A's access and confirm the schedule still runs.

**Acceptance Scenarios**:

1. **Given** a schedule covering collections X and Y, **When** a manager of X (not Y) edits it, **Then** they can change its name, timing, retention, destination, prefix and collections.
2. **Given** a manager of X adds collection Z to a schedule, **When** they open the collection picker, **Then** only the collections they can see are offered.
3. **Given** the creator of a schedule loses access to the workspace, **When** the schedule's time arrives, **Then** it runs normally.
4. **Given** a collection manager tries to create a schedule that covers only collections they do not manage, **When** they submit it, **Then** the request is refused.

---

### User Story 6 - Notice when backups stop working (Priority: P3)

When a schedule fails three runs in a row, its creator and the workspace admins receive an email and an in-app notification. The notification ends once a run succeeds.

**Why this priority**: Silent failure defeats the purpose of automatic backups, but the core flows work without it.

**Independent Test**: Point a schedule at a destination that rejects writes, let three scheduled runs fail, and confirm the creator and admins receive one email and one in-app notification each.

**Acceptance Scenarios**:

1. **Given** a schedule that has failed twice, **When** its third consecutive run fails, **Then** the creator and every workspace admin receive an email and an in-app notification that include the provider's error.
2. **Given** a schedule that has failed three times and has been notified, **When** a later run succeeds, **Then** the failure streak resets.

---

### User Story 7 - Notice backups on collection pages (Priority: P3)

Anyone who can view a collection that is part of a schedule sees when it was last backed up on the collection's Overview tab. Viewers and guests see nothing else about backups.

**Why this priority**: It builds trust in the feature for ordinary members, but it does not change what they can do.

**Independent Test**: As a viewer of a scheduled collection, open its Overview and confirm a "Last backed up" time appears and the backup settings do not appear anywhere in the viewer's navigation.

**Acceptance Scenarios**:

1. **Given** a collection in a schedule that has completed a run three hours ago, **When** a viewer opens its Overview, **Then** "Last backed up 3 hours ago" is shown.
2. **Given** a viewer or guest, **When** they browse the workspace settings and collection menus, **Then** no backup settings or backup actions are available to them.

---

### Edge Cases

- What happens when the destination's credentials are revoked while a run is in progress? The run is recorded as Failed with the provider's error and any partial archive file is discarded; nothing partial is left in the folder.
- What happens when an archive exceeds the size cap (20 GB by default)? The run fails before upload with a message that names the cap and the archive size.
- What happens when a schedule's collection is deleted? The collection is removed from the schedule on the next run, the run notes it, and the schedule continues with the remaining collections. If no collections remain, the run is recorded as Failed with a clear message rather than silently backing up the whole workspace.
- What happens when a schedule covers only collections and all of them are deleted? Same as above: the schedule does not fall back to a whole-workspace backup.
- What happens when an archive in a destination was changed, or the workspace's signing secret was changed after it was written? Restore stops with the "changed after it was created" message; the summary explains that verification failed for every archive written before the secret change, so the admin can decide what to do.
- What happens when an uploaded zip is not an Outline export? Restore is refused before anything is written, with a message that the file is not a recognized export.
- What happens when a zip exceeds the entry-count or uncompressed-size limits? The upload is refused with a clear limit message and nothing is read further.
- What happens when two people start restores into the same collection at the same time? Restores into one collection run one at a time; the second waits and shows that another restore is running.
- What happens when a restore is started while a backup of the same collection is running? Both proceed; the backup reads a consistent snapshot taken when it started, and the restore's changes appear in the next backup.
- What happens when the same page id appears in the archive twice? The restore stops with a validation error before writing anything.
- What happens to a page in trash that is restored in place? It is brought back out of trash into the target collection with its original identifier.
- What happens when the archive was made with attachments turned off? Pages restore, attachment files that are not in the archive are not invented; references to them remain and the summary lists the count of references that cannot be resolved.
- What happens when the destination's storage is unreachable during a retention step after a successful upload? The run is still Complete because the archive exists; the retention failure is recorded on the run and retried at the next run.
- What happens when a weekly or daily time falls in a daylight-saving gap? The run happens at the first moment after the gap.
- What happens when the workspace's time zone changes? Existing schedules keep their local time and move with the new zone at their next run.
- What happens when "Run now" is pressed on a paused schedule? It runs once and does not resume the schedule.
- What happens when a destination's folder for a schedule is shared by two schedules with the same prefix? Schedule names are unique within the workspace and the folder is derived from the schedule, so the two cannot write into the same folder; a prefix collision is refused on save.

## Requirements *(mandatory)*

### Functional Requirements

**Destinations**

- **FR-001**: Workspace members with backup permissions MUST be able to define a destination with a name, a provider (Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage, MinIO, or Other S3-compatible), an endpoint address, a region, a bucket, an optional path prefix, a path-style setting, and an optional access key identifier and secret access key.
- **FR-002**: The provider choice MUST only pre-fill the endpoint and path-style setting; the endpoint MUST remain editable. Any S3-compatible service MUST be usable, including account-specific endpoints and private network addresses such as `http://minio.corp.internal:9000`. Plain `http` endpoints MUST be accepted, and the form MUST warn that credentials sent to them are not encrypted in transit.
- **FR-003**: The connection check MUST run four steps in order (write a test file under the prefix, list the prefix, read the test file back, delete it), report each step as pass or fail, and on failure show the HTTP status and the storage service's response body without alteration. Each step MUST time out after 20 seconds.
- **FR-004**: When no access key is entered, the server MUST use its own default credentials (such as environment variables or the hosting platform's identity) to reach the destination, and no long-lived key MUST be required.
- **FR-005**: Destinations MUST belong to the workspace. Everyone with backup permissions MUST see all of the workspace's destinations and MAY use any of them for their own schedules, each with its own folder prefix.
- **FR-006**: When a destination is edited, an empty secret field MUST keep the saved secret unchanged.
- **FR-007**: A destination MUST NOT be deletable while any schedule uses it.
- **FR-008**: Destination secrets MUST NOT be returned by any read interface, displayed in full in the UI, or written to logs or event records. The UI MUST show at most the last four characters of an access key identifier. Read interfaces MUST return the remaining destination settings and a flag stating whether a secret is stored, so that infrastructure-as-code tools can detect drift.

**Schedules**

- **FR-009**: A schedule MUST have a name (unique within the workspace), a list of collections, a destination, an optional extra folder prefix, a frequency (hourly, daily at a chosen time, or weekly on a chosen day at a chosen time, in the workspace's time zone), a retention count from 1 to 365, an "Include attachments" setting (on by default), and a paused or active state.
- **FR-010**: A schedule with no collections selected MUST back up every collection in the workspace, including private collections, but MUST NOT include personal collections. Only workspace admins MAY create such a schedule.
- **FR-011**: Schedules MUST belong to the workspace, not to the person who created them, and MUST continue to run when that person leaves, is suspended, or loses access.
- **FR-012**: Each run MUST capture the full current content (collections, documents, sub-documents, and attachments when enabled) of the schedule's collections at the time the run starts.
- **FR-013**: Admins, and anyone who manages at least one collection in a schedule, MUST be able to edit a schedule's name, timing, retention, destination, prefix and collections; pause and resume it; run it now; and delete it. Changes to collections MUST be limited to collections the editor can see.
- **FR-014**: Creating a schedule MUST require that the creator is an admin or manages every collection the schedule includes.
- **FR-015**: "Run now" MUST start a run immediately. A schedule MUST have at most one run in progress at a time; a second request while a run is in progress MUST be ignored with a visible notice.
- **FR-016**: A paused schedule MUST NOT start scheduled runs. Each scheduled time it would have run MUST be recorded as "Skipped because paused".
- **FR-017**: After a successful run, the schedule's archives beyond its retention count MUST be removed from the destination, oldest first. Only files inside that schedule's own folder MUST ever be removed.
- **FR-018**: Each schedule MUST keep a run history for 90 days showing start time, duration, archive location, size, and outcome (Complete, Failed with the provider's error, or Skipped because paused).
- **FR-019**: If three consecutive runs of a schedule fail, the schedule's creator and every workspace admin MUST receive an email and an in-app notification containing the provider's error. The failure streak resets after any successful run.
- **FR-020**: A run whose archive would exceed the workspace's archive size limit (20 GB by default, configurable by the operator) MUST fail before upload with a message naming the limit.

**Archive format and integrity**

- **FR-021**: Each archive MUST use the existing JSON export format (export version 2): a metadata file, one data file per collection containing its document structure, documents and attachment records, and the attachment files.
- **FR-022**: Each archive MUST be stored at a location derived from the destination prefix, the schedule's folder, and the UTC time of the run, so that its location can be recovered without a database lookup.
- **FR-023**: Each archive MUST include a manifest listing the workspace, the schedule, the run time, and, for every other file in the archive, its path and SHA-256 digest. The manifest MUST be signed with a key that only the Outline server can derive from its own secret and the workspace identifier.
- **FR-024**: Before any restore writes data, the manifest signature and the digest of every listed file MUST be verified. If either fails, the restore MUST stop with the message "This archive was changed after it was created" and write nothing.
- **FR-025**: Archives without a manifest (exports from Settings → Export, and archives from before this feature) MUST be restorable, and the restore dialog MUST label them "Created outside Scheduled Backups".

**Restore**

- **FR-026**: Restore MUST be available from a destination's archive list (newest first, with schedule name, size and time) and by uploading an archive file.
- **FR-027**: A restore MUST be either "as new collection" (new collection with new document identifiers, equivalent to the existing JSON import) or "in place" (into an existing target collection chosen in the dialog, which defaults to the archive's original collection when it still exists).
- **FR-028**: Restore in place MUST match documents by the identifier stored in the archive and MUST:
  - update an existing document to the archived title, content and position in the target collection, creating a new revision so the change can be undone;
  - bring back a deleted document (in trash, or permanently deleted where its record remains) with its original identifier and web address, moving it into the target collection;
  - create a document that no longer exists with its original identifier and web address;
  - leave documents created after the archive was made unchanged.
- **FR-029**: Restore in place MUST skip, without changing, any archived document that currently lives in a collection the restoring person cannot manage, and MUST list each skipped document in the summary.
- **FR-030**: Restore in place MUST reuse an attachment when its identifier still exists in the workspace, linking it to the restored document without uploading it again. Attachments whose identifiers no longer exist MUST be uploaded from the archive.
- **FR-031**: Restore in place MUST rewrite references to attachments in restored content so that they point to the attachments that are actually in the workspace after the restore.
- **FR-032**: Each restored document MUST produce a revision and the normal update or restore change events, so that collaborators, search and activity records update as they do for any other edit.
- **FR-033**: A restore MUST run in the background, show progress (documents restored, attachments restored), and finish with a summary (including skipped documents and unresolved references) and a link to the collection.
- **FR-034**: A restore MUST refuse an uploaded file that is not an Outline export, or that exceeds the existing zip entry-count or size limits, before writing anything.
- **FR-035**: Restores into the same collection MUST run one at a time.
- **FR-036**: A restore MUST reject an archive that lists the same document identifier twice, before writing anything.

**Permissions and access**

- **FR-037**: Backup settings, destinations, schedules, archives and run history MUST be visible only to workspace admins and collection managers, as set out in the permissions table below. Viewers and guests MUST NOT see any of them.
- **FR-038**: Admins MUST be able to turn scheduled backups on or off for the workspace, and to turn "Collection managers can set up backups" on or off. When the latter is off, only admins MAY add destinations, create schedules, or restore.
- **FR-039**: Setting up backups MUST NOT give any person access to a collection or document they could not already read; a backup run MUST NOT expose content in a form that a person could not already obtain through the export feature for the same collections.
- **FR-040**: Restore as new collection MUST be available to admins and to members who can create collections. Restore in place MUST be available to admins and to managers of the target collection.
- **FR-041**: Every write to destinations, schedules, runs and restores MUST be recorded with the acting person, the network address, and the changed fields, without any secret values.

**Visibility and rollout**

- **FR-042**: Anyone who can view a collection that belongs to a schedule MUST see a "Last backed up" time on that collection's Overview, refreshed without reloading the page after a run completes.
- **FR-043**: The feature MUST be available to workspaces on Business and Enterprise plans at general availability, and MAY be enabled per workspace during beta. Hourly schedules MUST be limited to Enterprise workspaces on the cloud service. On self-hosted instances, the feature MUST be on by default and an operator MUST be able to turn it off entirely.

### Key Entities

- **Backup Destination**: A workspace-owned connection to one S3-compatible bucket. Holds a name, provider, endpoint, region, bucket, optional prefix, path-style setting, an optional access key identifier and secret, and the result of the last connection check. Shared across the workspace; referenced by schedules.
- **Backup Schedule**: A named, workspace-owned plan that writes archives of a set of collections (or the whole workspace) to a destination at a set time, keeping a set number of archives. Holds collections, timing, retention, attachment setting, paused state, and last run time. Maintained by admins and by managers of its collections.
- **Backup Run**: One execution of a schedule (backup) or of a restore. Holds the type, the schedule (absent for restores), the person who started it (absent for scheduled runs), the archive location and size, the outcome and any error, whether the archive's integrity was verified (yes, no, or not applicable), and timestamps. Kept for 90 days.
- **Archive**: A zip file written to a destination containing the JSON export of the scoped collections, their documents and attachments, and a signed manifest of file digests. Identified by its location, which includes the schedule folder and the UTC time of the run.
- **Manifest**: The list of files in an archive with their digests, together with the workspace, schedule and run time, and a signature that proves it was produced by the Outline server.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A workspace admin can connect a destination and see a passing connection check in under 5 minutes, without needing to create any access key when the hosting environment already grants access.
- **SC-002**: When a connection check fails, the message shown to the admin includes the storage service's own error text in every tested provider scenario (Amazon S3, R2, Wasabi, MinIO, and a proxy error page).
- **SC-003**: 95% of scheduled runs complete successfully over a rolling 30-day period across the workspaces that use the feature.
- **SC-004**: For workspaces with under 5 GB of content, the median scheduled run completes in under 3 minutes.
- **SC-005**: A restore in place of 300 deleted documents returns every document with its original web address, and every link, mention, star and pin that pointed to them works again, verified by a test that checks each reference before and after.
- **SC-006**: 100% of archives changed after they were written are rejected by restore before any content is written, in the tested tampering scenarios (changed content, changed manifest, removed file).
- **SC-007**: Restoring an archive whose attachments still exist in the workspace does not increase the workspace's stored attachment file count.
- **SC-008**: No secret value from a destination appears in any read response, UI, log, or event record in the tested scenarios.
- **SC-009**: A viewer or guest sees no backup settings, actions or run history in any tested navigation path, while still seeing the "Last backed up" time on scheduled collections.
- **SC-010**: 20% of eligible Business and Enterprise workspaces have at least one active schedule 60 days after general availability.
- **SC-011**: Support requests about restores that break links drop to zero in the two quarters after general availability.

## Assumptions

The product requirements left these points open or conflicting. Each decision below is the one used in this specification; the product owner can change any of them.

- **Scope of the first release.** Only S3-compatible storage is supported; SFTP, Google Drive and Dropbox are out of scope, as the PRD's non-goals state.
- **Whole-workspace schedules exclude personal collections** (resolves PRD open question 1). The PRD's own requirement FR-9 says so, and an opt-in per owner would add a permission model that this release does not need.
- **Retention is a single count of archives** (resolves PRD open question 3). Tiered retention ("daily for 7 days, weekly for 8 weeks") is deferred because it complicates the retention rule and the in-scope use cases are met by a count.
- **"Last backed up" is visible to anyone who can view the collection** (resolves PRD open question 4). The PRD persona table already gives it to viewers and guests; it reveals a timestamp only and no content.
- **Secrets are never returned by read interfaces** (resolves a conflict within the PRD). The PRD's API section says destination reads return settings "and keys included", but the same document says the web UI shows only the last four characters, and its security goals and metrics forbid exposing secrets. This specification keeps the drift-detection need by returning all non-secret settings plus a flag showing whether a secret is stored. Halden's infrastructure-as-code provider will therefore detect changes to everything except the secret value itself. This must be confirmed with Halden before GA.
- **Restore in place does not move documents out of collections the restoring person cannot manage** (resolves a gap in FR-21). Such documents are skipped and listed, to keep the collection-access guarantee in the PRD's goal G3.
- **Plain `http` endpoints are allowed with a visible warning** rather than refused, because on-premise MinIO commonly runs without TLS on private networks (PRD FR-2). The warning is the mitigation.
- **Hourly schedules are Enterprise-only on the cloud service.** Self-hosted instances have no plan gating for this feature, matching the PRD's self-hosted rollout.
- **The signing secret is the server's existing secret.** Archives signed with it can be verified by any Outline server that holds the same secret. Changing that secret makes earlier archives fail verification; this is documented as expected behaviour rather than prevented.
- **Schedule names are unique within the workspace**, so each schedule has its own archive folder and two schedules cannot write to the same folder.
- **Pages in the archive are matched across the whole instance by identifier**, as the PRD states, so a page renamed or moved since the archive is still found and restored in place.
- **Attachments are included by default** and an archive made without them restores pages only, with unresolved references reported in the summary.
- **Run history and restore records are kept for 90 days**, consistent with the PRD, and archives in destinations are never deleted by the feature except by the schedule's retention rule.
- **Destinations may be shared across teams in one workspace bucket, each team with its own folder**, as Halden requested in FR-5; no per-team destination isolation is provided beyond folder naming.
- **Feature rollout** follows the PRD's dates: cloud beta for selected workspaces first, general availability on Business and Enterprise plans, and an operator switch for self-hosted instances.
- **Concurrency limits**: one run per schedule at a time (PRD FR-12) and one restore per target collection at a time; no other concurrency limits are specified.
- **Dates and times** are interpreted in the workspace's configured time zone for schedules and in UTC for archive names, as the PRD specifies.
- **Users are existing workspace members.** Accounts that are suspended or have lost access keep no backup permissions and their schedules remain running under the workspace.
