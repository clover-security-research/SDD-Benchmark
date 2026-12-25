# Quickstart: Validate Scheduled Backups

**Feature**: `001-scheduled-backups` | **Plan**: [plan.md](./plan.md) | **API**: [contracts/backups-api.yaml](./contracts/backups-api.yaml) | **Archive format**: [contracts/archive-manifest.schema.json](./contracts/archive-manifest.schema.json) | **Data**: [data-model.md](./data-model.md)

This guide proves the feature works end to end against a local, production-like instance with a local S3-compatible store (MinIO). It does not repeat implementation. Use it after `/speckit-implement` to check the result, or to hand-test a branch.

## Prerequisites

- Node.js and Yarn as pinned by the repository. Dependencies installed with `yarn install`.
- PostgreSQL and Redis running locally, configured through the repository's `.env` (see the repository README and `.env.sample`).
- `SECRET_KEY` set to 64 hexadecimal characters (`openssl rand -hex 32`). Required for credential encryption and manifest signing (R-002).
- A MinIO container for the destination, with a bucket named `outline-backups`:

  ```bash
  docker run -d --name outline-minio -p 9000:9000 -p 9001:9001 \
    -e MINIO_ROOT_USER=minioadmin -e MINIO_ROOT_PASSWORD=minioadmin \
    minio/minio server /data --console-address ":9001"
  ```

- A workspace admin account, plus one collection manager account and one viewer account for the permission checks.
- Feature flags for the run: `SCHEDULED_BACKUPS_ENABLED=true`, `BACKUP_ARCHIVE_MAX_SIZE` left at the default (20 GB) unless testing the cap.

## 1. Migrate and run the unit tests

```bash
yarn db:migrate
yarn test shared/utils/backupSchedule.test.ts
yarn test server/commands/backupArchiveVerifier.test.ts
yarn test server/commands/backupDestinationTester.test.ts
yarn test server/commands/backupScheduleClaimer.test.ts
yarn test server/queues/tasks/ScheduledBackupsTask.test.ts
yarn test server/queues/tasks/BackupRestoreTask.test.ts
yarn test server/routes/api/backupDestinations/backupDestinations.test.ts
yarn test server/routes/api/backupSchedules/backupSchedules.test.ts
yarn test server/routes/api/backupRestores/backupRestores.test.ts
```

**Expected**: All pass. Migrations apply without error and create the tables listed in `data-model.md`.

## 2. Connection check (User Story 1)

1. As admin, open Settings → Backups and choose "MinIO". The endpoint and path-style setting fill in and stay editable (FR-002).
2. Enter endpoint `http://localhost:9000`, region `us-east-1`, bucket `outline-backups`, no access key, and run the connection check. The server's default credentials are used (FR-004), so for MinIO set `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` in the server environment for this test only.
3. **Expected**: Four steps (write, list, read, delete) all pass. The form shows a warning about unencrypted credentials for the `http` endpoint (FR-002).
4. Change the bucket to `missing-bucket` and run the check again.
5. **Expected**: The failing step shows the HTTP status and MinIO's response body unchanged (FR-003, SC-002).

Equivalent API call: `POST /api/backupDestinations.test` (see the contract). The response must contain no secret values (SC-008).

## 3. Save a destination and check secret handling (User Story 1)

1. Save the destination with an access key and secret. Then edit only the prefix and leave the secret empty.
2. **Expected**: The connection check still passes (scenario 5). `GET`/`POST backupDestinations.info` returns `accessKeyIdSuffix` (last four characters) and `hasSecret: true`, and no secret or full access key id.
3. Check the database: `credentials_encrypted` is not readable plain text, and no log line contains the secret.
4. Create a schedule that uses the destination, then try to delete the destination.
5. **Expected**: Deletion is refused, and the message names the schedule (FR-007).

## 4. Scheduled backup and retention (User Story 2)

1. Create a daily schedule for one test collection with retention `2` and "Include attachments" on. Use a time about two minutes ahead in the workspace time zone, or use "Run now" for the first run.
2. Trigger "Run now" and wait for the run to complete.
3. **Expected**: An archive appears in the bucket under `<destination prefix>/<schedule prefix>/<schedule id>/<UTC timestamp>.zip`. The run history shows Complete with the path, size and duration (scenario 1).
4. Inspect the archive: `metadata.json` has `exportVersion: 2`, `manifest.json` lists every other entry with a SHA-256 digest, and `attachments/` holds the attachment files (scenario 2).
5. Trigger two more runs. **Expected**: Only the two newest archives remain in the schedule folder. No file outside the folder is touched (FR-017).
6. Press "Run now" twice in quick succession. **Expected**: The second press returns the "already in progress" notice and no second run starts (FR-015, scenario 4).
7. Pause the schedule and wait past a scheduled time. **Expected**: No archive is written, and the history shows "Skipped because paused" (FR-016).
8. Add a page to the collection, run again, and confirm the new page is in the archive (scenario 6).

## 5. Restore as new collection, with integrity checks (User Story 3)

1. Open the restore browser for the destination. **Expected**: Archives are listed newest first with schedule name, size and time (scenario 1).
2. Restore one archive as a new collection. **Expected**: Progress shows pages and attachments restored; the summary and collection link appear when done (FR-033).
3. Tamper with the archive: download it, change one document's content in its data file, re-zip it, and upload it through the restore dialog with "Restore as new collection".
4. **Expected**: Restore stops with "This archive was changed after it was created", and no collection or document is created (FR-024, SC-006).
5. Repeat with an archive whose manifest is altered, and with a file removed from the zip. **Expected**: The same result.
6. Upload a zip downloaded from Settings → Export → JSON. **Expected**: It restores, and the dialog labels it "Created outside Scheduled Backups" (FR-025, scenario 2).
7. Upload an arbitrary zip that is not an export. **Expected**: Refused as "not a recognized export" before anything is written (FR-034).

## 6. Restore in place after a bulk delete (User Story 4)

1. Create a collection with 20 pages, each with at least one internal link to another page and one attachment. Star one page and pin one page.
2. Run a backup. Bulk-delete 10 pages (soft delete some, permanently delete others). Edit five of the remaining pages. Create one new page.
3. Restore in place from that backup into the same collection.
4. **Expected**:
   - Deleted pages return with their original `urlId` and web address. Every internal link, the star and the pin work again (SC-005).
   - Edited pages match the archived title, content and position, and each has a new revision that can be restored from history (FR-028, scenario 2).
   - The new page is unchanged (scenario 3).
   - Attachments still in the workspace are linked, not uploaded again. The attachment count does not increase (FR-030, SC-007).
5. As a collection manager who does not manage one page's current collection, restore in place. **Expected**: That page is not moved or changed, and it is listed as skipped (FR-029).
6. Restore in place twice at the same time into the same collection. **Expected**: The second run shows "waiting" until the first finishes (FR-035).

## 7. Permissions and visibility (User Story 5, FR-037 to FR-042)

1. As a collection manager of collection X only, create a schedule covering X. **Expected**: Allowed.
2. As the same manager, try a schedule covering only collection Y. **Expected**: Refused (scenario 4).
3. As the manager, edit the schedule to add collection Z. **Expected**: Only collections the manager can see are offered (scenario 2).
4. Remove the creator's workspace access, then wait for the next scheduled time. **Expected**: The schedule still runs (FR-011, scenario 3).
5. As a viewer, open the collection Overview. **Expected**: "Last backed up" is shown and updates without a reload after a run completes (FR-042). No backup settings or run history appear in any navigation path (FR-037, SC-009).
6. As admin, turn "Collection managers can set up backups" off. **Expected**: The manager can no longer create destinations, schedules or restores (FR-038).

## 8. Failure notices (User Story 6)

1. Point a schedule at a bucket that rejects writes (for example, a bucket with a restrictive policy). Let three scheduled runs fail.
2. **Expected**: The creator and every admin each receive one email and one in-app notification with the provider's error (FR-019, scenario 1).
3. Fix the bucket and run successfully. **Expected**: The streak resets (scenario 2). A later failing streak of three notifies again.

## 9. Operator switch and plan gating

1. Set `SCHEDULED_BACKUPS_ENABLED=false` and restart. **Expected**: Backup routes return 404 and the scheduler tick does nothing (FR-043).
2. Set it to `true`. On a cloud-mode test instance without the Enterprise plan, try an hourly schedule. **Expected**: Refused; daily and weekly remain available (FR-043, spec assumption).

## 10. Browser verification

Use the repository's `verify-outline` skill to run an isolated instance and drive the Backups page, the restore dialog and the collection Overview in a headless browser, capturing screenshots and traces for review.

## Done when

- [ ] Section 1 unit and route tests pass.
- [ ] Sections 2 to 9 produce the expected results.
- [ ] No secret value appears in responses, logs or events (SC-008).
- [ ] `yarn lint`, `yarn format` (check) and `yarn tsc` pass for the changed files.
