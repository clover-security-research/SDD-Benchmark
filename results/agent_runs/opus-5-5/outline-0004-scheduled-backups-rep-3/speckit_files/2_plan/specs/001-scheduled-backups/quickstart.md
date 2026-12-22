# Quickstart & Validation Guide: Scheduled Backups

**Feature**: `001-scheduled-backups` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

This guide lists runnable scenarios that prove the feature works end to end. Endpoint shapes are in [contracts/api.md](./contracts/api.md), the archive layout in [contracts/archive-format.md](./contracts/archive-format.md), and entities in [data-model.md](./data-model.md).

## Prerequisites

- Node and Yarn as required by `package.json`; `yarn install` completed.
- Local PostgreSQL and Redis as used for development (`.env` from `.env.sample`), migrations applied: `yarn db:migrate`.
- A local S3-compatible server for destinations, e.g. MinIO:

  ```bash
  docker run -d --name backup-minio -p 9100:9000 \
    -e MINIO_ROOT_USER=backupuser -e MINIO_ROOT_PASSWORD=backupsecret \
    minio/minio server /data
  docker run --rm --network host --entrypoint sh minio/mc -c \
    "mc alias set l http://127.0.0.1:9100 backupuser backupsecret && mc mb l/outline-backups"
  ```

- Because MinIO is on loopback, allow it for the instance: `ALLOWED_PRIVATE_IP_ADDRESSES=127.0.0.1` (this also validates the private-address rule: without it, saving must fail).
- Optional for scenario 1d: `BACKUP_SERVER_CREDENTIALS_ENABLED=true` and `AWS_ACCESS_KEY_ID`/`AWS_SECRET_ACCESS_KEY` set to the MinIO credentials.
- Start the app: `yarn dev:watch` (web + worker). For a production-like run, use the `verify-outline` skill.

## Automated checks

```bash
yarn tsc
yarn lint
# server – run individually (preferred over full suites)
yarn test server/utils/backups/BackupPathHelper.test.ts
yarn test server/utils/backups/BackupScheduleHelper.test.ts      # next-run, DST gap/repeat, catch-up
yarn test server/utils/backups/BackupManifest.test.ts            # sign/verify, tamper detection
yarn test server/utils/backups/BackupEndpointValidator.test.ts   # private address refusal/allow-list
yarn test server/utils/backups/BackupConnectionChecker.test.ts   # four steps, timeouts, truncation
yarn test server/policies/backupSchedule.test.ts                 # FR-014 matrix
yarn test server/routes/api/backupDestinations/backupDestinations.test.ts
yarn test server/routes/api/backupSchedules/backupSchedules.test.ts
yarn test server/routes/api/backupRuns/backupRuns.test.ts
yarn test server/queues/tasks/BackupSchedulerTask.test.ts
yarn test server/queues/tasks/BackupScheduleRunTask.test.ts      # retention, size limit, failures, notifications
yarn test server/commands/backupInPlaceRestorer.test.ts          # ids, revisions, skips, attachments
yarn test server/queues/tasks/JSONAPIImportTask.test.ts          # accepts exportVersion 2
```

Expected: all pass; tests cover the security assertions below (secrets never in responses/events/logs; cross-workspace ids skipped; non-admin restore refusal).

## Manual end-to-end scenarios

Sign in as an admin of a test workspace with collections A and B (each with nested pages, an image, a star, a pin and a mention linking between pages).

### 1. Destinations (US1)

a. Settings → Backups → Destinations → Add. Provider **MinIO**: endpoint `http://127.0.0.1:9100`, path style on, bucket `outline-backups`, prefix `outline`, keys `backupuser`/`backupsecret`. Click **Check connection**.
   **Expect**: write/list/read/delete all pass; `mc ls l/outline-backups/outline/` shows no `outline-check.txt`.
b. Change the secret to `wrong` and check. **Expect**: write fails with HTTP 403 and the provider message as plain text; list/read/delete "not run".
c. Save with the correct secret, then edit only the prefix leaving the secret empty, save, check. **Expect**: passes; `backupDestinations.info` shows `hasSecret: true`, `secretLastFour: "cret"` and no secret field.
d. (Optional) With server credentials enabled, save a destination with empty keys. **Expect**: allowed for admins only; check passes. With the env var off: "An access key is required."
e. Remove `127.0.0.1` from `ALLOWED_PRIVATE_IP_ADDRESSES`, restart, try to save/check, and try `http://169.254.169.254`. **Expect**: "This address is not allowed…" and no connection (verify with MinIO access logs).

### 2. Schedules and runs (US2)

a. Create schedule "Nightly" for A and B, daily at the next full hour, retention 2. **Expect**: `nextRunAt` in workspace time zone; folder defaults to `nightly`.
b. Click **Run now**, then click it again immediately. **Expect**: second click shows "A backup is already running for this schedule."; after completion run history shows Complete, path `outline/nightly/<UTC>.zip`, size, duration.
c. Download the archive (`mc cp`) and inspect: `metadata.json` with `exportVersion: 2`, `A.json`, `B.json`, attachment files, `outline-backup/manifest.json` + `.sig`.
d. Put `mc cp somefile l/outline-backups/outline/nightly/notes.txt` and `…/nightly/sub/2026-01-01T000000Z.zip`. Run three more times. **Expect**: only the newest 2 top-level archives remain; `notes.txt` and `sub/…` untouched.
e. Pause; set the schedule due (e.g. temporarily edit hour) and wait ≤10 min. **Expect**: history shows "Skipped because paused".
f. Stop MinIO and run 3 times. **Expect**: three Failed runs with the provider error; admins and the creator receive one email and one in-app notification without secrets; a fourth failure sends nothing more; restart MinIO and a success resets the counter.
g. Set `BACKUP_MAX_ARCHIVE_SIZE=1000`, restart, run. **Expect**: Failed "The archive is larger than the maximum of 1 KB"; no new object in the bucket.
h. Open collection A's Overview as a viewer. **Expect**: "Last backed up … ago", updating without reload after the next run.

### 3. Restore in place (US3)

a. After a backup of A: move some pages to trash, permanently delete others (empty trash), edit one page, create a new page.
b. Collection menu → **Restore from backup** → choose destination → newest archive → collection A → **Restore in place** into A.
   **Expect**: progress counters, then summary (restored/updated/created/skipped); deleted pages back at the same URLs; edited page has a new revision with archived content (previous version in history); new page untouched; stars, pins, mentions and links to restored pages work; existing attachments reused (no new attachment rows for them).
c. Modify one byte of a file inside the archive (`zip` update) and upload it as a new object in the folder; restore it. **Expect**: "This archive was changed after it was created"; nothing written (compare `documents` count/`updatedAt`).

### 4. Restore as new / uploaded archive (US4)

a. Settings → Export → JSON; download the zip; Restore from backup → **Upload**. **Expect**: label "Created outside Scheduled Backups"; Restore as new collection creates a new collection with new page ids.
b. As a non-admin manager who cannot read B, try to restore the A+B archive. **Expect**: refused before anything is written.
c. Upload a non-zip / oversized file. **Expect**: clear failure, nothing written.

### 5. Shared schedules (US5)

As admin, make Priya manager of A and B and Tom manager of B and C. Priya creates "Litigation weekly" (A, B). As Tom: change weekday → saved and audited with Tom as actor; add C → saved; change destination → refused; remove A → refused; schedule view shows A as "and 1 other collection" if Tom cannot read A.

### 6. Admin controls (US6)

a. Turn off "Collection managers can set up backups". **Expect**: Tom no longer sees Settings → Backups or the menu entry; existing schedules keep running.
b. Admin creates a schedule with no collections. **Expect**: shown as "Whole workspace"; archive contains every non-personal collection including private ones.
c. Turn off scheduled backups. **Expect**: due schedules record Skipped; settings show the feature as off. Set `SCHEDULED_BACKUPS_ENABLED=false`: Settings → Backups disappears.
d. Sign in as a viewer and a guest. **Expect**: no backup settings or actions anywhere; API calls return 403.

## Database spot checks

```sql
-- secret is encrypted (binary), never plaintext
SELECT name, "accessKeyId", length("secretAccessKey"), "secretLastFour" FROM backup_destinations;
-- one run in progress per schedule is enforced
SELECT "scheduleId", count(*) FROM backup_runs WHERE state IN ('pending','running') GROUP BY 1 HAVING count(*) > 1; -- expect 0 rows
-- audit events contain no secrets
SELECT name, data FROM events WHERE name LIKE 'backup%' ORDER BY "createdAt" DESC LIMIT 20;
```
