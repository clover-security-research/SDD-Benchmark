# Quickstart: Validating Scheduled Backups

This guide lists runnable checks that show the feature works end to end. It references the [contracts](./contracts/) and [data model](./data-model.md) rather than repeating them. Implementation detail belongs in `tasks.md`.

## Prerequisites

- A development environment set up as usual: Node per `package.json` `engines`, Yarn, PostgreSQL and Redis. Run `yarn install` and `yarn db:migrate` so the new `backup_*` tables exist.
- A local S3-compatible target. MinIO in Docker is enough:

  ```bash
  docker run -d --name outline-backup-minio -p 9100:9000 \
    -e MINIO_ROOT_USER=backupkey -e MINIO_ROOT_PASSWORD=backupsecret123 \
    minio/minio server /data
  docker exec outline-backup-minio mc alias set local http://127.0.0.1:9000 backupkey backupsecret123
  docker exec outline-backup-minio mc mb local/outline-backups
  ```

- Because MinIO runs on loopback, a self-hosted dev instance must allow it explicitly (FR-006):

  ```bash
  BACKUP_ALLOW_PRIVATE_ENDPOINTS=true
  ALLOWED_PRIVATE_IP_ADDRESSES=127.0.0.1
  ```

  Without these settings, Check connection must fail with "This endpoint address is not allowed". That failure is itself a check to run.
- Two workspace users besides the admin: **Mara**, who manages collections A and B, and **Tom**, who manages B and C. A viewer, **Vic**, can read A.

## Automated checks (preferred)

Run the targeted test files; avoid running the full suites.

```bash
yarn test shared/utils/BackupScheduleHelper.test.ts             # next-run, DST gap/overlap, weekly, hourly offset (R8)
yarn test server/utils/crypto.test.ts                            # HKDF key + HMAC helpers (R11)
yarn test server/utils/ZipHelper.test.ts                         # rejectUnsafePaths, aggregate limits (R13)
yarn test plugins/backups/server/lib/ArchiveVerifier.test.ts     # verified/unsigned/failed matrix (archive-format.md)
yarn test plugins/backups/server/lib/BackupStorageClient.test.ts # SSRF refusal, own-bucket refusal, redaction, 20 s timeout
yarn test server/policies/backups.test.ts                        # role × ability matrix (SC-007)
yarn test plugins/backups/server/api/backupDestinations.test.ts  # secret never returned, keep/re-enter rules, delete refusal
yarn test plugins/backups/server/api/backupSchedules.test.ts     # field-level rules, folder isolation, 409 on Run now
yarn test plugins/backups/server/api/backupRestores.test.ts      # listing scope, restore permission checks
yarn test plugins/backups/server/tasks/BackupSchedulerTask.test.ts # due selection, catch-up collapse, paused → skipped
yarn test plugins/backups/server/tasks/BackupRunTask.test.ts     # archive content, size limit abort, retention scope
yarn test server/commands/backupInPlaceRestorer.test.ts          # update/undelete/create/copy matrix, attachments
yarn test server/queues/tasks/ExportJSONTask.test.ts             # existing JSON export unchanged (v1, no manifest)
yarn test server/queues/tasks/JSONAPIImportTask.test.ts          # accepts v1 and v2, legacy scratch input
```

Tests that use a mock S3 server inject a fake `BackupStorageClient` from `plugins/backups/server/lib/__mocks__/`. Tests that need a real S3 API are skipped unless `BACKUP_TEST_S3_ENDPOINT` is set.

Then run the static checks: `yarn lint`, `yarn tsc`.

## Manual end-to-end scenarios

Start the app with `yarn dev:watch`, or use the `verify-outline` skill for an isolated production build. Sign in as the admin.

### 1. Destination and Check connection (US1)

1. Go to **Settings → Backups → Destinations → Add destination**. Choose provider **MinIO**: the endpoint and path style are pre-filled and stay editable.
2. Enter endpoint `http://127.0.0.1:9100`, region `us-east-1`, bucket `outline-backups`, prefix `outline`, and the keys above.
3. Click **Check connection**. **Expected**: four ticks (write, list, read, delete), and no `outline/outline-check.txt` left in the bucket.
4. Change the secret to `wrong` and check again. **Expected**: the write step fails with HTTP 403 and `SignatureDoesNotMatch` as plain text, and list, read and delete show "Not run".
5. Save with the correct keys. Then edit only the name and leave the secret empty. **Expected**: saved, and a check still passes.
6. Edit the bucket to `other-bucket` with an empty secret. **Expected**: save is refused with the re-enter message.
7. Call `backupDestinations.info` with an API key. **Expected**: the response has `hasSecret: true` and `secretLast4: "t123"`, and contains no secret field (FR-008).

### 2. Schedule, run and retention (US2)

1. Create the schedule **Nightly — departments**: collections A and B, the destination above, daily at the current local time plus 2 minutes, keep 2, include attachments on.
2. Wait. **Expected**: within 5 minutes of the due time a run appears with state Complete, and an object exists at `outline/nightly-departments-xxxxxx/<UTC>.zip`.
3. Press **Run now** twice quickly. **Expected**: the second press shows "A backup is already running for this schedule."
4. After two more successful runs, **expected**: only the 2 newest archives remain. A file `notes.txt` placed manually in the folder is never deleted.
5. Stop MinIO and run now three times. **Expected**: each run is Failed with the storage error, and after the third the admin receives an email and an in-app notification, sent only once.
6. Pause the schedule and let a due time pass. **Expected**: the run history shows "Skipped because paused".
7. Set `BACKUP_MAX_ARCHIVE_SIZE=1024` and run. **Expected**: the run fails with the limit in the message, and no new `.zip` appears (FR-024).

### 3. Tamper check (US4)

1. Download an archive with `mc cp`, change a byte in one collection JSON, re-zip it, and upload it back under the same folder.
2. Open **Collection A → ⋯ → Restore from backup** and select that archive. **Expected**: the dialog shows "This archive was changed after it was created", and a restore attempt writes nothing.
3. Repeat the test by removing `outline-backup/manifest.sig` only. **Expected**: the archive is still treated as changed, not as unsigned.
4. Upload a zip from **Settings → Export → JSON**. **Expected**: it is labeled "Created outside Scheduled Backups". As Mara, in-place restore is refused; as the admin, it is allowed.

### 4. Restore in place (US3)

1. After a complete run of A, do the following in A: delete page P1 (trash), permanently delete page P2 (empty the trash), edit page P3, and create page P4.
2. Restore the latest archive **in place** into A as Mara. **Expected**:
   - P1 and P2 return at their original URLs (`/doc/<slug>-<original urlId>`).
   - P3 shows the archived content, with the edited version still in History.
   - P4 is unchanged.
   - Existing stars and pins on P1 work.
   - The summary counts and the collection link are shown, and progress updated during the run.
3. As Tom, who does not manage A, restore that archive in place into C. **Expected**: P3's archived copy lands in C as a **new** page ("restored as a copy"), and the original P3 in A is unchanged.
4. Start two restores into A at once. **Expected**: the second is refused as already in progress.

### 5. Shared maintenance (US5) and visibility (US6, US7)

1. As Mara, create a weekly schedule with A and B. Try to save it with no collections. **Expected**: refused.
2. As Tom, edit it: change the weekday and add C. **Expected**: both succeed. Then try to remove A or change the destination. **Expected**: both are refused (403).
3. As Tom, browse the destination's archives. **Expected**: only archives in the folders of schedules Tom maintains are listed. As the admin, all archives are listed.
4. As Vic, open A's Overview. **Expected**: "Last backed up …" is shown and updates live after the next run. Vic's sidebar and settings show nothing about backups.
5. As the admin, turn off **Collection managers can set up backups**. **Expected**: Mara no longer sees Backups in Settings, and the schedules keep running.

### 6. Security edge checks

- A destination endpoint of `http://169.254.169.254` or `http://localhost:9100` is refused on cloud and by default on self-hosted.
- A destination with Outline's own `AWS_S3_UPLOAD_BUCKET_NAME` and endpoint is refused (FR-005).
- On cloud (`URL=https://app.getoutline.com` in a test env), empty keys are refused even with `BACKUP_ALLOW_SERVER_CREDENTIALS=true`.
- An uploaded zip with an entry `../../evil.json` is refused before restore starts.
- In the audit log, a secret change shows `secretChanged: true` and never shows the value.
