# Quickstart: Validating Scheduled Backups

**Feature**: `001-scheduled-backups` | **Date**: 2026-12-25

A run guide for proving the feature works end to end once it is implemented. It does not contain implementation code. Object shapes and routes are in [contracts/api.md](./contracts/api.md), the archive layout in [contracts/archive-format.md](./contracts/archive-format.md), tables in [data-model.md](./data-model.md).

## Prerequisites

- Node.js and yarn as required by `package.json`; Docker for PostgreSQL, Redis and MinIO.
- A development environment for Outline (`.env.development` copied from `.env.sample`, `SECRET_KEY` and `UTILS_SECRET` set).
- The MinIO client `mc`, or any S3 client, to look into the bucket.

## Setup

```bash
# Databases used by Outline
docker compose up -d

# An S3-compatible destination on a private address
docker run -d --name backup-minio -p 9000:9000 -p 9001:9001 \
  -e MINIO_ROOT_USER=minio -e MINIO_ROOT_PASSWORD=minio12345 \
  minio/minio server /data --console-address ":9001"
mc alias set local http://127.0.0.1:9000 minio minio12345
mc mb local/outline-backups
```

Add to `.env.development`:

```bash
# MinIO listens on a loopback address, which is refused unless allowed
ALLOWED_PRIVATE_IP_ADDRESSES=127.0.0.1
BACKUPS_ENABLED=true
# Small limit to exercise the size check quickly (bytes); default is 20 GB
# BACKUPS_MAX_ARCHIVE_SIZE=1048576
```

```bash
yarn install
yarn db:migrate
yarn dev:watch      # web, worker, cron, websockets and collaboration services
```

Sign in as an admin, open **Settings → Backups**, switch on **Enable scheduled backups** and choose the workspace time zone.

## Automated checks

Run the specific files that cover the change (preferred over whole suites):

```bash
yarn test server/policies/backupSchedule.test.ts
yarn test server/policies/backupDestination.test.ts
yarn test server/storage/backups/BackupEndpointValidator.test.ts
yarn test server/storage/backups/BackupStorageClient.test.ts
yarn test server/models/BackupSchedule.test.ts
yarn test server/utils/BackupSigner.test.ts
yarn test server/utils/BackupArchiveVerifier.test.ts
yarn test server/utils/JSONArchiveWriter.test.ts
yarn test server/queues/tasks/ExportJSONTask.test.ts
yarn test server/queues/tasks/BackupRunTask.test.ts
yarn test server/queues/tasks/BackupRestoreTask.test.ts
yarn test server/routes/api/backupDestinations/backupDestinations.test.ts
yarn test server/routes/api/backupSchedules/backupSchedules.test.ts
yarn test server/routes/api/backupRestores/backupRestores.test.ts
yarn test server/queues/tasks/JSONAPIImportTask.test.ts

yarn tsc
yarn lint
yarn format
```

Expected: all pass, with no type or lint errors.

## Scenario 1 — Connect a destination (User Story 1)

1. Settings → Backups → Destinations → **Add destination**. Choose **MinIO**.
   - Expected: endpoint and path-style switch are pre-filled and editable.
2. Enter endpoint `http://127.0.0.1:9000`, region `us-east-1`, bucket `outline-backups`, prefix `outline`, access key `minio`, secret `minio12345`. Press **Check connection**.
   - Expected: write, list, read and delete all pass. `mc ls local/outline-backups/outline/` shows no leftover test file.
3. Change the secret to a wrong value and check again.
   - Expected: the write step fails with a status and the service's reason shown as plain text.
4. Restore the right secret and save. Edit the destination, change only the prefix, leave the secret empty, save, and check again.
   - Expected: the check still passes.
5. Inspect the API response of `backupDestinations.info` and `backupDestinations.list` in the browser's network panel.
   - Expected: no `secretAccessKey` anywhere; `hasSecret: true`; `secretUpdatedAt` present.
6. Remove `ALLOWED_PRIVATE_IP_ADDRESSES`, restart, and press Check connection again; also try endpoint `http://169.254.169.254` with the allow-list in place.
   - Expected: both are refused before any request is sent.

## Scenario 2 — Schedule, run and retention (User Story 2)

1. Create two collections with a few pages, one with an image attachment.
2. Schedules → **New schedule**: name `Nightly — departments`, both collections, the destination above, daily at an hour of your choice, keep `2`, attachments on.
   - Expected: saved, with a next run time in the workspace's time zone.
3. Press **Run now** three times, waiting for each run to finish; press it once more while a run is in progress.
   - Expected: three runs with state Complete, size and duration in the history; the extra press reports that a run is already in progress.
   - Expected: `mc ls local/outline-backups/outline/nightly-departments/` shows exactly the two newest `…Z.zip` files.
4. Put an unrelated file into the folder (`mc cp README.md local/outline-backups/outline/nightly-departments/notes.txt`) and run again.
   - Expected: `notes.txt` is still there; still two archives.
5. Download the newest archive and unzip it.
   - Expected: `metadata.json` with `exportVersion` 2, one `.json` per collection, the attachment under `uploads/`, and `outline-backup/manifest.json` plus `manifest.sig`.
6. Pause the schedule and wait past a due time (set the hour to the next full hour to keep the wait short).
   - Expected: nothing new in the bucket; history shows Skipped — paused.
7. Uncomment `BACKUPS_MAX_ARCHIVE_SIZE=1048576`, restart, attach a file larger than 1 MB and run.
   - Expected: the run fails with a message naming the limit; no new object in the folder.

Timing check for SC-003: set a daily schedule to the next full hour and confirm the run's start time is within 5 minutes of it.

## Scenario 3 — Restore in place (User Story 3)

1. Run the schedule once. Note the URL of two pages in the first collection and add a link to one of them from a page in another collection.
2. Delete one of the pages, edit the title and body of the other, and create a new page in the collection.
3. Collection menu → **Restore from backup** → pick the destination, the newest archive, **Restore in place**.
   - Expected: progress is shown, then a summary with 1 brought back, 1 restored, 0 skipped.
   - Expected: the deleted page opens at its original URL; the edited page shows the archived title and content, and its history has one new revision by you above the earlier ones; the new page is unchanged and still in the sidebar; the link from the other collection works.
4. Start the same restore again.
   - Expected: it completes with pages reported as unchanged and no new revisions.
5. Tamper test: download an archive, change one character in a collection file, re-zip it, upload it over the original key with `mc cp`, and try to restore it.
   - Expected: "This archive was changed after it was created"; no page changes.

## Scenario 4 — Collection managers (User Story 4)

Use three accounts: an admin, member A who manages collections X and Y, member B who manages only Y and can view Z.

1. As A: add a destination and a schedule for X and Y.
   - Expected: both saved. Adding Z is refused.
2. As B: open the schedule, change its day and pause it.
   - Expected: saved; X is shown only as "1 other collection".
3. As B: try to change the destination or prefix, or delete the schedule.
   - Expected: refused.
4. As B: open Restore from backup on Y and browse the destination.
   - Expected: only archives that contain Y are listed.
5. As admin: switch off **Collection managers can set up backups**.
   - Expected: A and B no longer see Backups in Settings; calling `backupSchedules.list` as A returns an authorization error; the schedule still runs at its next due time.

## Scenario 5 — Restore as new collection and uploads (User Story 5)

1. As admin: Settings → Export → JSON, download the zip. Restore from backup → **Upload an archive** → **Restore as new collection**.
   - Expected: the dialog and the run history show "Created outside Scheduled Backups"; a new collection appears with new page ids; existing collections are unchanged.
2. Restore a scheduled archive as a new collection.
   - Expected: verification status Verified; new collection with new page ids.
3. As member B (toggle on again): restore an archive containing X and Y as a new collection.
   - Expected: only Y is created; the summary does not mention X.

## Scenario 6 — Visibility (User Story 6)

1. As a viewer of a scheduled collection, open its Overview while an admin presses Run now.
   - Expected: "Last backed up …" updates without a reload and shows nothing about the destination or schedule.
2. Change the destination's secret to a wrong value and run the schedule three times.
   - Expected: after the third failure the admin and the schedule's creator each receive one in-app notification and one email naming the schedule and a short reason; a fourth failure sends nothing more.
3. As admin, open the audit log (requires the audit log entitlement) or query the `events` table.
   - Expected: entries for the destination and schedule changes, pause, resume, manual runs and restores, with actor and IP address and no secret values.

## Database spot checks

```sql
-- One active run per schedule, never more
SELECT "scheduleId", count(*) FROM backup_runs
 WHERE type = 'backup' AND state IN ('queued','running') GROUP BY 1 HAVING count(*) > 1;

-- The secret is stored encrypted (binary), never as text
SELECT id, "accessKeyId", octet_length("secretAccessKey") FROM backup_destinations;

-- Restored page kept its identifiers
SELECT id, "urlId", "deletedAt", "revisionCount" FROM documents WHERE id = '<page id>';
```

## Cleanup

```bash
docker rm -f backup-minio
```
