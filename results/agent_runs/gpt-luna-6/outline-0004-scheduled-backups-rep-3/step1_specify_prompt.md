$speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/outline.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# PRD: Scheduled Backups

| | |
|---|---|
| **Status** | Draft v0.5, in review |
| **Author** | Marisol Ventura (Product) |
| **Engineering lead** | Daniel Okonkwo (Platform & Data) |
| **Design** | Freya Lund |
| **Contributors** | Ravi Shankar (Import & export pipeline), Elif Demir (Self-hosted & enterprise), Owen Clarke (Support) |
| **Last updated** | 7 December 2026 |
| **Target release** | 1.16 (cloud beta 1 February 2027, feature freeze 26 March 2027, GA 20 April 2027) |
| **Tracking** | Community discussions "Automatic backups to S3" and "Restore from a JSON export without breaking links" (both in the top 15 by votes), support tags `backup` and `restore` |

## 1. Summary

Outline gets automatic, off-site backups into storage the customer owns, and a restore that puts things back the way they were.

1. **Destinations.** Connect any S3-compatible bucket: Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage (interoperability mode) or a self-hosted MinIO.
2. **Schedules.** Back up one or more collections, or the whole workspace, hourly, daily or weekly, keeping the last N archives.
3. **Restore.** Pick an archive from a destination (or upload one) and restore it as a new collection, or in place, so pages come back with their original ids and every link, mention, star and bookmark keeps working.

The archive format is the JSON export we already ship (Settings → Export → JSON), plus a signed manifest. Most of the work is connecting pieces that exist: `ExportJSONTask`, `JSONAPIImportTask`, the cron task runner and our S3 storage code.

## 2. Background and problem

Today a backup of Outline is an admin clicking **Export** and downloading a zip. Self-hosted customers back up Postgres instead, which only helps if the whole instance is lost, not when one team deletes half a collection. And when people do restore from a JSON export, the import creates brand-new pages: every link to a restored page, every mention, star and pinned page breaks.

What we heard (12 calls, October – November 2026; 58 support tickets tagged `backup` or `restore` in the last two quarters; 520 votes across the two community threads):

- "Our auditors want proof of a daily off-site copy in our own AWS account. Right now an admin exports every Friday and uploads it by hand." — IT lead, Halden Freight
- "We run Outline on EC2 with an instance profile. We don't create long-lived access keys for anything any more, and our security team won't approve one for this." — Cloud platform engineer, Halden Freight
- "Our object storage is MinIO on the internal network. Nothing leaves the building." — Platform engineer, Corvid Analytics
- "Each practice group runs its own collections and wants its own copy in its own bucket. IT can't be the bottleneck for forty practice heads." — Knowledge manager, Marlow & Finch LLP
- "Someone bulk-deleted half our Runbooks. Restoring the export gave us 300 new pages with new URLs and every link in every incident ticket was dead." — SRE lead, Nordlicht Energie
- "We manage every SaaS setting in Terraform. If the provider can't read a resource back, it can't tell when someone changed it in the UI." — DevOps lead, Halden Freight

34% of workspaces that ran a workspace export in the last 90 days ran it four or more times: the manual version of this feature. 11 of the 58 tickets are restores that broke links.

## 3. Goals

- **G1. Automatic off-site copies.** A workspace can have a current copy of its content outside Outline without anyone clicking anything.
- **G2. Restore puts things back.** Restoring a page or collection brings back the same pages: same ids and URLs, so links, mentions, stars and pins keep working.
- **G3. Collections stay the unit of access.** A backup of a collection contains that collection. Setting up backups does not let anyone read a collection they could not read before.
- **G4. Your storage, your keys.** Outline only writes backups to storage the workspace has connected itself. Nothing about backups uses Outline's own storage or Outline's own cloud accounts.
- **G5. Works with the storage customers already have,** including self-hosted object storage on a private network, on Outline cloud and self-hosted alike.
- **G6. Archives you can trust.** If an archive is changed after Outline wrote it, restore notices.

### Non-goals

- No incremental or differential backups in this release; every run writes a full archive of its scope.
- No destinations other than S3-compatible storage (SFTP, Google Drive and Dropbox are on the 2027 H2 list).
- No client-side encryption by Outline; customers use their bucket's own encryption settings.
- No restore of a single paragraph or revision; restore works on pages and collections. Revision history already covers single edits.

## 4. Success metrics

- 20% of Business and Enterprise workspaces have at least one active schedule 60 days after GA.
- 95% of scheduled runs complete successfully; median run under 3 minutes for workspaces under 5 GB.
- Support tickets tagged `restore` that mention broken links drop to zero in the two quarters after GA.
- Self-hosted: 30% of instances reporting telemetry have a schedule within 90 days.

## 5. Personas and access

| Persona | What they do |
|---|---|
| **Workspace admin** | Connects destinations, creates schedules for any collection or for the whole workspace, restores anything, turns the feature on or off for the workspace. |
| **Collection manager** (Manage permission on a collection; in most workspaces any member who creates a collection manages it) | Connects destinations, schedules backups of the collections they manage, restores into collections they manage. |
| **Member, viewer, guest** | See "Last backed up 3 hours ago" on the Overview tab of a collection that is in a schedule. Nothing else changes for them. |
| **Instance operator** (self-hosted) | Nothing to set up: backups run on the existing worker and cron. |

Admins can switch off **Collection managers can set up backups** under Settings → Backups if they want backups to be an IT-only tool. It is on by default because Marlow & Finch, Nordlicht and most of the design partners run collections team by team.

## 6. User flows

### Flow A — Connect a destination

1. Lukas, IT lead at Halden, opens **Settings → Backups → Destinations → Add destination**.
2. He picks **Amazon S3** (the provider list fills in the endpoint and path style), enters the bucket `halden-outline-backups`, region `eu-central-1`, prefix `outline/`, and leaves the access key fields empty because Outline runs on EC2 with an instance profile.
3. He clicks **Check connection**. Outline writes a small file, lists the prefix, reads the file back and deletes it, and shows four green ticks.
4. He saves. The destination now appears in the destination picker for everyone who can set up backups in the workspace.

### Flow B — Schedule a backup

1. Lukas creates **Nightly — departments**: collections Engineering, Finance, People and Legal, destination "Halden S3", daily at 02:00, keep 30.
2. He leaves **Include attachments** on.
3. The next morning the run history shows the archive `outline/nightly-departments/2027-02-02T02-00-04Z.zip` (1.8 GB, 2m 41s).

### Flow C — A practice group runs its own backups

1. Priya manages the Litigation and Litigation Templates collections at Marlow & Finch.
2. She adds a destination for her group's Wasabi bucket, then a schedule **Litigation weekly** with both collections.
3. Her colleague Tom manages Litigation Templates. When Priya is on leave, Tom moves the schedule to Sunday and adds the new collection Litigation Precedents to it.

### Flow D — Restore after a bulk delete

1. Nordlicht's Runbooks collection lost 300 pages to a bulk delete on Tuesday.
2. Jonas, its manager, opens **Runbooks → ⋯ → Restore from backup**, picks the destination, and sees the archives in it, newest first.
3. He picks Monday night's archive and **Restore in place**.
4. The 300 pages come back with their original URLs. Pages edited since Monday get a new revision with Monday's version, so he can undo per page. Pages created since Monday are untouched.

## 7. Functional requirements

### 7.1 Destinations

- **FR-1.** A destination has a name, a provider (Amazon S3, Cloudflare R2, Backblaze B2, Wasabi, Google Cloud Storage, MinIO, Other S3-compatible), an endpoint URL, a region, a bucket, an optional path prefix, a path-style switch, and an access key id and secret access key.
- **FR-2.** The provider list only pre-fills the endpoint and path style; the endpoint stays editable. Any S3-compatible service must work, including account-specific R2 endpoints, Wasabi regions and MinIO at addresses like `http://minio.corp.internal:9000`. Plain `http` endpoints are allowed, because on-premise MinIO often has no TLS on the internal network.
- **FR-3.** **Check connection** runs four steps against the destination: write `outline-check.txt` under the prefix, list the prefix, read the file back, delete it. Each step shows a tick or a failure. On failure Outline shows the HTTP status and the response body the storage service returned, as-is. MinIO, Wasabi and R2 all put the real reason in the body ("SignatureDoesNotMatch", "AccessDenied: bucket policy", a proxy page), and in 9 of the 14 export-to-S3 tickets we looked at that body was the answer.
- **FR-4.** The access key id and secret access key are optional. When both are empty, the connection uses the Outline server's default AWS credential chain (environment variables, instance profile, IRSA), the same way Outline's own file storage connects on AWS. This is how Halden runs, and it means no long-lived key to rotate.
- **FR-5.** Destinations belong to the workspace, not to the person who added them. Everyone who can set up backups sees all of the workspace's destinations in the picker and can use any of them for their schedules, with their own prefix. Halden wants one company bucket with a folder per team, not forty buckets.
- **FR-6.** When editing a destination, a secret field left empty keeps its saved value, so people can change the prefix or the endpoint without asking IT for the key again.
- **FR-7.** A destination can be deleted only when no schedule uses it.

### 7.2 Schedules

- **FR-8.** A schedule has a name, a list of collections, a destination, an optional extra prefix, a frequency (hourly, daily at a time, weekly on a day at a time, in the workspace's time zone), a retention count (keep the last 1 – 365 archives) and an **Include attachments** switch (on by default).
- **FR-9.** A schedule with no collections selected backs up the whole workspace: every collection, including private ones, but not personal collections, matching **Export all** with "Include private collections" on. Only admins can create a whole-workspace schedule.
- **FR-10.** Schedules belong to the workspace, not to a person. They keep running when the person who created them leaves, is suspended or loses access. Each run backs up the full content of the selected collections as it is at run time, so pages and sub-pages added since the schedule was created are always in the next archive.
- **FR-11.** Schedules are maintained together. Admins, and anyone who manages one of the collections in a schedule, can edit it (name, timing, retention, destination, prefix, collections), pause and resume it, run it now, or delete it. Marlow & Finch keeps related collections in one schedule, and either practice head has to be able to look after it (Flow C). When adding collections to a schedule, the picker shows the collections the editor can see.
- **FR-12.** **Run now** starts a run immediately. A schedule has at most one run in progress; a second Run now while one is running is ignored with a toast.
- **FR-13.** After a successful run, archives of that schedule beyond the retention count are deleted from the destination, oldest first. Only files in the schedule's own folder are touched.
- **FR-14.** Run history per schedule: start time, duration, archive path, size, outcome (Complete, Failed with the provider's error, Skipped because paused). Kept for 90 days.
- **FR-15.** If a run fails three times in a row, the schedule's creator and workspace admins get an email and an in-app notification.

### 7.3 Archive format

- **FR-16.** Archives are zip files in the existing JSON export format (`exportVersion` 2): `metadata.json`, one JSON file per collection with its `documentStructure`, pages and attachments, and the attachment files. The JSON format already carries each page's `id` and `urlId` and each attachment's `id`, which is what in-place restore needs.
- **FR-17.** Archive path: `<destination prefix>/<schedule prefix or schedule slug>/<UTC timestamp>.zip`.
- **FR-18.** Each archive includes `manifest.json`: the workspace id, the schedule id, the run time, and for every file in the archive its path and SHA-256. The manifest is signed with HMAC-SHA256 using the workspace's backup signing key, derived from the workspace id and the server's `SECRET_KEY`. The signature is stored in `manifest.sig`.

### 7.4 Restore

- **FR-19.** **Restore from backup** opens a browser for a chosen destination that lists all archives under the destination's prefix, newest first, with schedule name, size and time. People can also **Upload an archive** to restore a zip they downloaded, including zips made with Settings → Export → JSON.
- **FR-20.** Two modes:
  - **Restore as new collection** — creates a new collection with new page ids, exactly like the JSON import does today.
  - **Restore in place** — restores into an existing collection (the target collection, chosen in the dialog; it defaults to the archive's collection when that still exists).
- **FR-21.** Restore in place matches pages by their page id from the archive:
  - A page that exists is updated to the archived title, content and position in the target collection's structure, as a new revision, so it can be undone from history.
  - A page that was deleted (in trash, or permanently deleted where the row is still present) is brought back with its original id and `urlId`.
  - A page that is not in Outline any more is created with its original id and `urlId`.
  - Pages created after the archive was made are left alone.
  Page ids in Outline are UUIDs that are unique across the whole instance, which is what lets restore find a page even after it was renamed or moved.
- **FR-22.** Attachments in the archive whose attachment id still exists in Outline are reused as they are and linked to the restored page, rather than uploaded again. Nordlicht's archives are 40 GB, almost all attachments that never changed. Other attachments are uploaded from the archive, as the JSON import does.
- **FR-23.** Before restoring, Outline checks the archive: the manifest signature against the workspace's backup signing key, and the SHA-256 of every file listed in the manifest. If either does not match, the restore stops with "This archive was changed after it was created" and nothing is written.
- **FR-24.** Archives without a manifest — zips from Settings → Export, and archives from before this release — can be restored too. The dialog marks them "Created outside Scheduled Backups" so people know where they came from.
- **FR-25.** Restore runs in the background, shows progress (pages restored, attachments restored), and finishes with a summary and a link to the collection.

## 8. System design

### 8.1 Components

| Component | New / reused | Notes |
|---|---|---|
| `BackupDestination`, `BackupSchedule`, `BackupRun` models | New | See §9. |
| `BackupStorageClient` | New | Wraps `@aws-sdk/client-s3` (already a dependency for `S3Storage`): `put` (multipart `Upload`), `list`, `get` (stream), `delete`. |
| `BackupSchedulerTask` | New `CronTask` | Every 5 minutes; enqueues a `BackupRunTask` for each due, unpaused schedule. |
| `BackupRunTask` | New, reuses `ExportJSONTask` | Builds the archive and uploads it. |
| `BackupRestoreTask` | New, reuses `JSONAPIImportTask` | Downloads, checks and restores an archive. |
| `backupDestinations.*`, `backupSchedules.*`, `backups.*` routes | New | §10. |
| Settings → Backups, collection menu entries, Overview "Last backed up" | New UI | |

### 8.2 Connecting to storage

`BackupStorageClient` builds an `S3Client` for each destination from its settings — `endpoint`, `region`, `forcePathStyle`, and `credentials` when an access key is set — the same construction `S3Storage` uses for Outline's own storage, so MinIO, R2 and B2 quirks (path style, checksum headers, region `auto`) are handled in one place. When no access key is set, `credentials` is left out and the SDK resolves credentials itself (FR-4). Outline cloud and self-hosted run the same code path; there is no extra network setup for private-network storage (G5).

**Check connection** (FR-3) runs in the API request with a 20-second timeout per step. The provider's error body is passed through to the UI unchanged.

### 8.3 Running a backup

1. `BackupSchedulerTask` finds due schedules and enqueues `BackupRunTask({ scheduleId })`. Run now enqueues the same task.
2. `BackupRunTask` takes a Redis lock per schedule (FR-12), loads the schedule and its destination, and loads the collections to back up.
3. Runs don't belong to a person (FR-10), so they don't go through any one user's access. The task loads collections the way `collections.export_all` does: `Collection.unsafeFindAll` with the `withDocumentStructure` scope, filtered to the workspace and to the schedule's `collectionIds` (or all non-personal collections when the list is empty), with private collections included. Document structure, pages and attachments then go through `ExportJSONTask.exportCollections`.
4. The archive is written to a temporary file, the manifest is computed and signed, and the zip is uploaded with a multipart upload.
5. Retention (FR-13) lists the schedule's folder and deletes the oldest archives beyond the count.
6. The run row is updated and the collection Overview "Last backed up" times are refreshed over the websocket.

### 8.4 Restoring

1. `backups.restore` records a `BackupRun` of type restore and enqueues `BackupRestoreTask` with the destination and archive key, or with the uploaded file's attachment id.
2. The task streams the archive to a temporary file and opens it with `ZipHelper` (existing entry-count and size limits).
3. If `manifest.json` is present, it checks the signature and the listed hashes (FR-23). Otherwise it continues and marks the run "Created outside Scheduled Backups" (FR-24).
4. **As new collection:** hands the parsed export to the `JSONAPIImportTask` pipeline unchanged.
5. **In place:** for each page in the archive, `Document.findByPk(id, { paranoid: false })`; update or restore it as in FR-21, setting `collectionId` to the target collection and rebuilding the target's `documentStructure` from the archive. Attachments: `Attachment.findByPk(id)`; reuse if found (FR-22), else upload. References in content are rewritten with the existing `rewriteAttachmentReferences`.
6. Each restored page gets a revision and a `documents.update` or `documents.restore` event, so collaborators and search update as usual.

## 9. Data model

**`backup_destinations`**

| Column | Type | Notes |
|---|---|---|
| `id` | uuid | |
| `teamId` | uuid | |
| `createdById` | uuid | |
| `name` | string | |
| `provider` | enum | |
| `settings` | jsonb | `{ endpoint, region, bucket, prefix, forcePathStyle, accessKeyId }` |
| `secretAccessKey` | blob, `@Encrypted` | Null when using the server's credentials. |
| `lastCheckedAt`, `lastCheckResult` | timestamp, jsonb | From Check connection. |

**`backup_schedules`**

| Column | Type | Notes |
|---|---|---|
| `id` | uuid | |
| `teamId`, `createdById`, `destinationId` | uuid | |
| `name`, `prefix` | string | |
| `collectionIds` | uuid[] | Empty = whole workspace (FR-9). |
| `frequency`, `hour`, `weekday` | enum, int, int | |
| `retention` | int | 1 – 365. |
| `includeAttachments` | boolean | |
| `pausedAt`, `lastRunAt` | timestamp | |

**`backup_runs`**: `id`, `teamId`, `scheduleId` (null for restores), `type` (backup / restore), `userId` (who started it; null for scheduled runs), `archiveKey`, `size`, `state`, `error`, `verified` (true / false / null for archives without a manifest), timestamps. Retained 90 days by the existing cleanup task pattern.

## 10. API

All routes are `POST`, authenticated, under `/api/`.

| Route | Who | Notes |
|---|---|---|
| `backupDestinations.list` | Anyone who can set up backups | All destinations in the workspace. |
| `backupDestinations.info` | Anyone who can set up backups | |
| `backupDestinations.create` / `.update` / `.delete` | Admins, and the person who added it | |
| `backupDestinations.check` | Anyone who can set up backups | Check connection; also accepts unsaved settings from the Add form. |
| `backupSchedules.list` / `.info` | Admins; managers of a collection in the schedule | |
| `backupSchedules.create` / `.update` / `.delete` / `.run` / `.pause` | See §11 | |
| `backups.list` | Anyone who can set up backups | Archives in a destination. |
| `backups.restore` | See §11 | `{ destinationId, key }` or `{ attachmentId }`, `mode`, `collectionId`. |

`backupDestinations.list` and `.info` return each destination as it is stored, settings and keys included, so the Terraform provider Halden is building with us can read a destination back and detect drift. The web UI shows only the last four characters of keys.

## 11. Permissions

| Action | Who |
|---|---|
| Turn the feature on or off, toggle **Collection managers can set up backups** | Workspace admins |
| See and use destinations | Admins; collection managers while the toggle is on |
| Add a destination | Admins; collection managers while the toggle is on |
| Edit or delete a destination | Admins; the person who added it |
| Create a schedule | Admins (any collections, or the whole workspace); collection managers (collections they manage) |
| Edit, pause, run or delete a schedule | Admins; anyone who manages one of its collections (FR-11) |
| Restore as new collection | Admins; members who can create collections |
| Restore in place | Admins; managers of the target collection |

Viewers and guests never see backup settings.

## 12. Rollout and configuration

- Feature flag `backups` per workspace on cloud during beta (1 February 2027), then on for Business and Enterprise plans at GA. Self-hosted: on by default, can be disabled by the operator with `BACKUPS_ENABLED=false`.
- Workspace settings under Settings → Backups: **Enable scheduled backups** (admins), **Collection managers can set up backups** (admins, default on).
- `BACKUP_MAX_ARCHIVE_SIZE` (env, default 20 GB) caps a single archive; a run over the cap fails with a clear message.
- Hourly schedules are Enterprise-only on cloud.

## 13. Metrics and logging

- Events: `backupDestinations.create` / `.update` / `.delete`, `backupSchedules.create` / `.update` / `.delete` / `.run`, `backups.restore`, with the actor, IP and the changed fields (secrets never logged).
- Run history (FR-14) doubles as the evidence Halden's auditors asked for.
- Metrics: runs by outcome, run duration, archive size, restore duration, Check connection failures by provider.

## 14. Milestones

| Date | Milestone |
|---|---|
| 14 December 2026 | Design review |
| 11 January 2027 | Destinations + Check connection behind flag |
| 1 February 2027 | Cloud beta with Halden, Marlow & Finch, Nordlicht; self-hosted beta with Corvid |
| 1 March 2027 | Restore in place |
| 26 March 2027 | Feature freeze |
| 20 April 2027 | GA in 1.16 |

## 15. Open questions

1. Should whole-workspace schedules also include personal collections, as an opt-in for each owner?
2. Do we want an SFTP destination before Google Drive?
3. Should retention also support "keep daily for 7 days, weekly for 8 weeks"? Two design partners asked.
4. Should the "Last backed up" indicator be visible to viewers, or only to members?

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Halden Freight | Logistics, 1,800 seats, cloud (Enterprise) | Daily off-site copy in their own AWS account, no long-lived keys, Terraform | Lukas Brenner, IT lead |
| Corvid Analytics | Data consultancy, 240 seats, self-hosted | Backups to MinIO on the internal network | Sana Iqbal, platform engineer |
| Marlow & Finch LLP | Law firm, 900 seats, cloud (Business) | Practice groups run their own backups to their own buckets | Priya Raman, knowledge manager |
| Nordlicht Energie | Energy utility, 3,100 seats, self-hosted on AWS | Restore in place without breaking links; 40 GB archives | Jonas Weber, SRE lead |
</prd>
