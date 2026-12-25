# Quickstart: Validating Scheduled Backups

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

A run guide for proving the feature works end to end once it is implemented. It contains no implementation code. Shapes and rules are in [contracts/api.md](./contracts/api.md), [contracts/permissions.md](./contracts/permissions.md), [contracts/archive-format.md](./contracts/archive-format.md) and [data-model.md](./data-model.md).

## Prerequisites

- Node and yarn as required by `package.json`; Docker for Postgres and Redis (`docker-compose.yml`).
- An S3-compatible test bucket. Locally, MinIO works:

  ```bash
  docker run -d --name backup-minio -p 127.0.0.1:9000:9000 \
    -e MINIO_ROOT_USER=minio -e MINIO_ROOT_PASSWORD=minio12345 \
    minio/minio server /data
  docker exec backup-minio mc alias set local http://127.0.0.1:9000 minio minio12345
  docker exec backup-minio mc mb local/outline-backups
  ```

- A workspace with three users: an admin, a member **Priya** who is `admin` of collection A, a member **Tom** who is `admin` of collection B and can only view A, plus a viewer and a guest.

## Setup

```bash
docker compose up -d redis postgres
yarn install
yarn db:migrate
```

Add to `.env` for a local MinIO, which is a loopback address and an `http` endpoint, so the operator must allow it (FR-003, FR-004):

```bash
ALLOWED_PRIVATE_IP_ADDRESSES=127.0.0.1
# Defaults, shown for reference:
# BACKUPS_ENABLED=true
# BACKUPS_ALLOW_SERVER_CREDENTIALS=false
# BACKUPS_MAX_ARCHIVE_SIZE=21474836480
```

Start the app with the worker (schedules need only the worker; the cron service adds the hourly safety sweep and the daily cleanup):

```bash
yarn dev:watch
```

## Automated checks

Run the specific files, not the whole suite.

```bash
# Policies and the permission matrix (contracts/permissions.md, cases 1 – 12)
yarn test server/policies/backupSchedule.test.ts
yarn test server/policies/backupDestination.test.ts
yarn test server/routes/api/backupSchedules/backupSchedules.test.ts
yarn test server/routes/api/backupDestinations/backupDestinations.test.ts
yarn test server/routes/api/backupRestores/backupRestores.test.ts
yarn test server/routes/api/backupArchives/backupArchives.test.ts

# Storage client: address filtering, http rule, no redirects, bounded error text
yarn test server/storage/backups/BackupStorageClient.test.ts

# Archive format: manifest, signature, classification, test vectors
yarn test server/utils/BackupArchiveHelper.test.ts

# Scheduling: next run time, time zones, daylight saving, catch-up
yarn test shared/utils/BackupScheduleHelper.test.ts

# Tasks
yarn test server/queues/tasks/BackupScheduleRunTask.test.ts
yarn test server/queues/tasks/BackupRestoreInPlaceTask.test.ts
yarn test server/commands/backupDocumentRestorer.test.ts

# Unchanged behavior of the pipelines that were refactored
yarn test server/queues/tasks/ExportJSONTask.test.ts
yarn test server/queues/tasks/JSONAPIImportTask.test.ts

yarn tsc && yarn lint && yarn format:check
```

**Expected**: all pass. The export and import tests pass without edits to their assertions, which shows the refactor did not change existing behavior.

## Scenario 1: Connect a destination (Story 1)

1. As the admin, open Settings → Backups → Destinations → Add. Choose **MinIO**.
   - **Expect**: endpoint and addressing style are pre-filled and editable.
2. Enter `http://127.0.0.1:9000`, region `us-east-1`, bucket `outline-backups`, prefix `team`, the keys. Click **Check connection**.
   - **Expect**: four steps pass; a warning that the endpoint is unencrypted; no `.outline-check-*` object remains (`mc ls local/outline-backups/team/`).
3. Change the secret to a wrong value and check again.
   - **Expect**: the write step fails with the status and the storage service's reason as plain text; the other three show as not run.
4. Save. As Priya, open the same page.
   - **Expect**: the destination is listed; the access key id shows four characters; no secret anywhere, including the network response.
5. As the admin, edit the prefix only, leaving the secret empty, and save. Then edit the bucket, leaving the secret empty.
   - **Expect**: first save succeeds; second is refused asking for the secret again.
6. Remove `ALLOWED_PRIVATE_IP_ADDRESSES`, restart, check connection.
   - **Expect**: "address is not allowed", and MinIO's access log shows no request. Restore the setting afterwards.
7. Try endpoints `http://169.254.169.254` and `https://localhost`.
   - **Expect**: both refused without a request being sent.
8. As the viewer and as the guest, open Settings.
   - **Expect**: no Backups entry; `POST /api/backupDestinations.list` returns 403.

## Scenario 2: Schedule and run (Story 2)

1. As Priya, create a daily schedule for collection A on the destination.
   - **Expect**: collection B is not selectable; "Whole workspace" is not offered.
2. Click **Run now**. Click it again immediately.
   - **Expect**: one run; the second click reports a run already in progress.
3. When complete:
   - **Expect**: exactly one object `team/<folder>/<UTC time>Z.zip`; run history shows start, duration, path, size, Complete; collection A's Overview shows "Last backed up" without a reload, also for the viewer.
4. Download the zip and list it.
   - **Expect**: `metadata.json`, one JSON file for A, attachments, `.outline-backup/manifest.json` and `manifest.sig`.
5. Set retention to 1 and run twice more.
   - **Expect**: one archive remains in the folder. A file `notes.txt` placed in the folder by hand is still there.
6. Pause the schedule and move its time to two minutes from now.
   - **Expect**: no archive; run history shows Skipped, paused.
7. Resume, set the time two minutes ahead, wait.
   - **Expect**: a run starts within five minutes of the set time.
8. Stop MinIO, run three times.
   - **Expect**: three failed runs with the storage reason; one email and one in-app notification to the admins and to Priya, not three; existing archives untouched after MinIO returns.
9. Suspend Priya. Wait for the next due time.
   - **Expect**: the schedule still runs; admins are notified to review the destination if Priya added it.

## Scenario 3: Shared schedules (Story 5)

1. As the admin, create a schedule with collections A and B.
2. As Tom: change the day and time; pause; resume; run now; add a third collection he manages.
   - **Expect**: all succeed.
3. As Tom: change the destination, the folder, the retention count; remove collection A; delete the schedule; add a collection he can only view.
   - **Expect**: all refused with the explanation; the schedule is unchanged after each attempt.
4. As Tom, with no access to collection A, view the schedule.
   - **Expect**: A's name is absent; "1 other collection" is shown.
5. As Tom, remove collection B.
   - **Expect**: removed.

## Scenario 4: Whole workspace (Story 6)

1. As the admin, create a schedule with scope Whole workspace and run it.
   - **Expect**: the archive has every non-personal collection, including private ones, and no personal collection.
2. As Priya, call `backupSchedules.info`, `.run` and `backupRestores.create` for it.
   - **Expect**: refused.
3. Remove every collection from a collection-scoped schedule and let it come due.
   - **Expect**: nothing written; run recorded as Skipped, no collections; admins notified; scope still "Selected collections".

## Scenario 5: Restore in place (Story 3)

1. Back up collection A. Note the URL of two pages and a page that links to them.
2. Delete one page, edit another, create a new page, then permanently delete a fourth page from the trash.
3. Collection menu → **Restore from backup** → the destination → the archive → **Restore in place**.
   - **Expect**: progress counts update; on completion a summary and a link.
4. Check:
   - The deleted page is back at its original URL; the inbound link works; a star on it still resolves.
   - The edited page shows the archived content; history has a new revision by the person restoring and the earlier edit is still there.
   - The permanently deleted page exists again with its original id.
   - The new page is unchanged.
5. Start two in-place restores into A at once.
   - **Expect**: the second is refused.
6. As Tom (not a manager of A), attempt the same restore through the API.
   - **Expect**: refused.

## Scenario 6: Tampering (Stories 3 and 4, SC-009)

For each case, modify a copy of an archive and put it back at the same key in the schedule's folder, then start a restore.

| Change | Expect |
|---|---|
| Edit a collection JSON | "This archive was changed after it was created"; nothing in the workspace changes |
| Add a file | same |
| Remove a file | same |
| Delete `.outline-backup/` | same; it is **not** offered as "Created outside Scheduled Backups" |
| Replace with an archive from another workspace | same |

Then upload a zip made with Settings → Export → JSON.

- **Expect**: marked "Created outside Scheduled Backups" with the cannot-verify statement; restore needs confirmation; restored pages are all attributed to the person restoring.

## Scenario 7: Hostile archive (SC-010)

Build a zip by hand whose collection file lists (a) the id of a page in another workspace, (b) the id of a page in a private collection the tester cannot access, (c) the id of an attachment the tester cannot access. Upload it as Priya and restore in place into collection A with confirmation.

- **Expect**: pages (a) and (b) are unchanged, still in their collections, with no new revision; the summary lists the entries as not restored with one generic reason; the attachment in (c) is not linked or readable through any restored page.

## Scenario 8: Browse and restore as new (Story 4)

1. With archives from Priya's schedule and from Tom's schedule in the same destination, open the archive browser as Priya.
   - **Expect**: only Priya's archives. The admin sees both.
2. As Priya, call `backupRestores.create` naming Tom's archive key.
   - **Expect**: refused.
3. Restore Priya's archive as a new collection.
   - **Expect**: a new private collection with new page ids; collection A unchanged.

## Scenario 9: Governance (Story 7)

1. As the admin, turn off "Collection managers can set up backups".
   - **Expect**: Priya loses the Backups settings and gets 403 from the API; her schedule keeps running and is visible to the admin.
2. Turn off "Enable scheduled backups" and let a schedule come due.
   - **Expect**: no run; nothing deleted in Outline or the bucket. Turn it on: one catch-up run.
3. Restart with `BACKUPS_ENABLED=false`.
   - **Expect**: no Backups settings for anyone; no runs.

## Evidence to collect

- Test output of the commands above.
- For secrets (SC-011): search the worker and web logs, the `events` table, notification emails and all API responses captured during the scenarios for the secret value. Expect zero matches.
- For addresses (SC-012): the MinIO access log and a request log on a second local port that is not allowlisted. Expect zero requests to the latter.
- The repository's `verify-outline` skill can drive scenarios 1, 2, 5 and 9 in a real browser and capture screenshots.
