# Quickstart: Validating Scheduled Backups

**Feature**: `001-scheduled-backups` | Contracts: [contracts/api.md](./contracts/api.md), [contracts/archive-format.md](./contracts/archive-format.md), [contracts/configuration.md](./contracts/configuration.md) | Data: [data-model.md](./data-model.md)

This is a run-and-check guide. It contains no implementation.

## Prerequisites

- Node and Yarn as required by `package.json`; PostgreSQL and Redis from `docker-compose.yml`.
- An S3-compatible test bucket that is **not** the instance's own upload bucket. For local work, a second MinIO container is the simplest:

  ```bash
  docker run -d --name backup-minio -p 9100:9000 \
    -e MINIO_ROOT_USER=backupkey -e MINIO_ROOT_PASSWORD=backupsecret \
    minio/minio server /data
  docker run --rm --network host --entrypoint sh minio/mc -c \
    "mc alias set b http://127.0.0.1:9100 backupkey backupsecret && mc mb b/outline-backups"
  ```

- Because that bucket is on a loopback address, allow it explicitly in `.env` (this is the one operator step the spec describes for private storage):

  ```bash
  ALLOWED_PRIVATE_IP_ADDRESSES=127.0.0.1
  BACKUPS_ENABLED=true
  ```

## Setup

```bash
yarn install
yarn db:migrate
yarn dev:watch        # runs web, worker, websockets, collaboration and cron services
```

Sign in as a workspace admin, open Settings → Backups and turn on **Enable scheduled backups**.

## Automated checks

Run the specific files (not the whole suite):

```bash
yarn test server/storage/backups/BackupStorage.test.ts
yarn test server/utils/BackupManifest.test.ts
yarn test shared/utils/BackupScheduleHelper.test.ts
yarn test server/policies/backup.test.ts
yarn test server/routes/api/backupDestinations/backupDestinations.test.ts
yarn test server/routes/api/backupSchedules/backupSchedules.test.ts
yarn test server/routes/api/backupRestores/backupRestores.test.ts
yarn test server/queues/tasks/BackupRunTask.test.ts
yarn test server/queues/tasks/BackupRestoreTask.test.ts
yarn test server/commands/backupInPlaceRestorer.test.ts
yarn test server/queues/tasks/ExportJSONTask.test.ts     # unchanged output after the writer extraction
yarn test server/queues/tasks/JSONAPIImportTask.test.ts  # manifest files ignored; attribution flag
yarn tsc && yarn lint
```

## Scenarios

Each scenario states what to do and what must be true afterwards.

### 1. Connect a destination (User Story 1)

1. Add a destination: provider MinIO, endpoint `http://127.0.0.1:9100`, region `us-east-1`, bucket `outline-backups`, prefix `acme`, path style on, the key and secret above.
2. Click **Check connection**.

Expect: an unencrypted-traffic warning for `http`; four ticks; no object left under `acme/`. `backupDestinations.info` shows no secret and `hasSecret: true`.

3. Repeat the check with a wrong secret. Expect the write step failed with status 403 and the storage code (`SignatureDoesNotMatch`), later steps "not run".
4. Remove `ALLOWED_PRIVATE_IP_ADDRESSES`, restart, check again. Expect "This address is not allowed" and no request reaching MinIO (its access log stays empty).
5. Try endpoint `http://169.254.169.254` with that range allowlisted. Expect the same refusal.
6. Try to save a destination pointing at the instance's own upload bucket. Expect a refusal.

### 2. Schedule and run (User Story 2)

1. Create a daily schedule for two collections, retention 1, on the destination.
2. Click **Run now** twice quickly.

Expect: one run; the second click reports that a run is already in progress. On completion an object `acme/<folder>/<timestamp>.zip`; history shows Complete with size and duration; the zip contains exactly the two collections plus `backup-manifest.json` and `backup-manifest.sig`.

3. Run now again after it completes. Expect the first archive deleted and any unrelated object you placed in the folder untouched.
4. Pause the schedule and set its time a few minutes ahead. Expect a Skipped entry at that time and no new object.
5. Set `BACKUPS_MAX_ARCHIVE_SIZE=1024`, restart, run. Expect Failed with a message naming the limit and no new object or incomplete multipart upload in the bucket.

### 3. Restore in place (User Stories 3 and 4)

1. Back up a collection. Then delete two of its pages, edit a third and create a new one.
2. Collection menu → **Restore from backup** → pick the archive → **Restore in place**.

Expect: deleted pages back at their old URLs and positions; the edited page has a new revision by you with the archived content and the previous version in history; the new page unchanged; a summary with counts and a link.

3. Move one page to another collection, restore again. Expect it listed as not restored, unchanged, with no hint of where it lives.
4. Download the archive, change one byte in a collection JSON, put it back at the same key, restore. Expect "This archive was changed after it was created." and no page changes. Repeat after deleting the two manifest entries, and after adding an extra file; same result.

### 4. Team-run backups (User Story 5)

With two non-admin members, one managing collections A and B, the other managing only A:

- The first can create a destination and a schedule for A and B.
- The second can see it, retime, pause, resume, run and remove A (only while B remains), and is refused when changing the destination, folder or retention, adding a collection or deleting it.
- A collection the second member cannot read appears only as a count.
- Turning off **Collection managers can set up backups** hides Backups for both and refuses their requests; the schedule keeps running.

### 5. Restore as new collection and uploads (User Story 6)

1. Restore a scheduled archive as a new collection. Expect a new private collection managed by you, new page ids, original untouched.
2. Upload a zip from Settings → Export → JSON. Expect the label "Created outside Scheduled Backups", a required confirmation, and the run recorded as unverified.
3. As a non-admin, call `backupArchives.list` on a shared destination. Expect only archives whose every collection you manage; `backupRestores.create` with another team's archive id or a guessed key is refused.

### 6. Indicator and controls (User Stories 7 and 8)

- With a collection's Overview open as a viewer, complete a run. Expect "Last backed up …" to appear or update without reloading.
- Turn the workspace switch off. Expect Backups entry points gone, requests refused, and no run at the next scheduled time.
- Check the audit log for destination, schedule, run and restore entries, and confirm none contains the secret.

## Notes for operators

- Scheduled runs depend on the hourly cron tick (the `cron` service in `yarn dev`, or an hourly call to the cron endpoint in production).
- Workers need free temp space up to `BACKUPS_MAX_ARCHIVE_SIZE`.
- Verification depends on `SECRET_KEY` staying the same; see the recovery path in [contracts/archive-format.md](./contracts/archive-format.md).
