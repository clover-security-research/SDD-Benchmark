# Quickstart & Validation Guide: Scheduled Backups

**Feature**: `001-scheduled-backups` | **Contracts**: [contracts/api.md](./contracts/api.md), [contracts/archive-format.md](./contracts/archive-format.md) | **Data model**: [data-model.md](./data-model.md)

This guide proves the feature works end to end. Implementation details belong in `tasks.md`.

## Prerequisites

- The repository dev setup works: `yarn install`, a Postgres and Redis reachable via `.env`, and `yarn db:migrate` applied, including the new `backup_*` migrations and `collections.lastBackedUpAt`.
- Docker is available, to run a local S3-compatible server (MinIO).
- Self-hosted mode: `URL` must not be a cloud URL, so `env.isCloudHosted` is false.
- `TMPDIR` must have free space at least equal to the largest archive you will test.

## 1. Local S3-compatible destination

```bash
docker run -d --name outline-minio -p 9000:9000 \
  -e MINIO_ROOT_USER=backupuser -e MINIO_ROOT_PASSWORD=backupsecret123 \
  minio/minio server /data
docker run --rm --network host --entrypoint sh minio/mc -c \
  "mc alias set local http://127.0.0.1:9000 backupuser backupsecret123 && mc mb local/outline-backups"
```

The endpoint resolves to loopback, so add it to the operator allowlist (FR-006):

```bash
ALLOWED_PRIVATE_IP_ADDRESSES=127.0.0.1
BACKUPS_ENABLED=true
BACKUPS_MAX_ARCHIVE_SIZE=21474836480   # optional, default 20 GB
```

Start the app with `yarn dev:watch`, which includes the `worker` service. The `BackupSchedulerTask` repeatable job is registered at startup, so no cron setup is needed.

## 2. Automated tests (preferred validation)

Run each spec file individually (AGENTS.md):

```bash
# Pure logic
yarn test shared/utils/BackupScheduleHelper.test.ts        # next-run, DST gap/overlap, weekly, hourly (R3)
yarn test plugins/backups/server/helpers/BackupSigningHelper.test.ts   # HKDF key, sign/verify, tamper detection (R5)
yarn test plugins/backups/server/helpers/BackupArchiveVerifier.test.ts # missing/extra/modified files, foreign team, no manifest
yarn test plugins/backups/server/helpers/BackupErrorHelper.test.ts     # truncation, control chars, secret redaction (R8)
yarn test plugins/backups/server/helpers/BackupFolderHelper.test.ts    # traversal, nesting, overlap (FR-015)

# Authorization
yarn test server/policies/backup.test.ts                    # read/update/redirect/updateTarget matrix (FR-033–FR-040)
yarn test plugins/backups/server/helpers/BackupAccess.test.ts # canSetUpBackups, browsableFolders, toggle off

# API
yarn test plugins/backups/server/api/backupDestinations.test.ts  # secret never returned, keep/clear/re-enter rules, delete-in-use
yarn test plugins/backups/server/api/backupSchedules.test.ts     # co-maintenance limits, whole-workspace admin-only, run-in-progress
yarn test plugins/backups/server/api/backups.test.ts             # archives listing scope, restore authorization

# Tasks and commands (BackupStorageClient mocked via an in-memory fake in plugins/backups/server/helpers/__mocks__)
yarn test plugins/backups/server/tasks/BackupSchedulerTask.test.ts  # due selection, idempotency, paused → skipped, disabled → skipped
yarn test plugins/backups/server/tasks/BackupRunTask.test.ts        # archive contents, size limit abort, retention after success only, failure streak notify once
yarn test plugins/backups/server/tasks/BackupRestoreTask.test.ts    # verify-before-write, new vs in-place dispatch
yarn test server/commands/documentsInPlaceRestorer.test.ts          # update/restore/create/skip matrix, attachment reuse, ids preserved
yarn test server/queues/tasks/ExportJSONTask.test.ts                 # regression: export output unchanged after helper refactor
```

Then run the static checks: `yarn lint`, `yarn tsc`, `yarn format`.

## 3. End-to-end validation scenarios

Use the `verify-outline` skill, or run them manually in the browser. Create an admin **A**, a member **M** who manages the collections "Litigation" and "Templates", a member **T** who manages only "Templates", and a viewer **V**.

### S1 — Destination and Check connection (US1, FR-001–FR-011)

1. As A, open Settings → Backups → Destinations → Add. Pick **MinIO**. The endpoint and path style are pre-filled and editable.
2. Enter `http://127.0.0.1:9000`, bucket `outline-backups`, and keys `backupuser` / `backupsecret123`, then click **Check connection**.
   - **Expected**: write, list, read and delete all pass, and `mc ls local/outline-backups` shows no `.outline-check-*` file.
3. Change the secret to a wrong value and check again.
   - **Expected**: write fails with HTTP 403 and the MinIO body shown as plain text, and the other steps are **not run**.
4. Save. Run `backupDestinations.info` with A's API key.
   - **Expected**: the response has no `secretAccessKey`, plus `hasSecret: true` and `secretLastFour: "t123"`.
5. Edit only the prefix, leaving the secret empty, and save. Check connection passes, so the secret was kept.
6. Change the endpoint to `http://localhost:9000` without the secret.
   - **Expected**: 400 "Enter the secret access key again to use a new endpoint".
7. Remove `127.0.0.1` from `ALLOWED_PRIVATE_IP_ADDRESSES`, restart, and check.
   - **Expected**: the write step fails with a refused-address message. An endpoint of `http://169.254.169.254` is always refused.

### S2 — Scheduled and manual runs, retention (US2, FR-012–FR-024)

1. As A, create **Nightly — departments** with 2 collections, the MinIO destination, daily at the next whole minute + 2 in your time zone, retention 2, and attachments on.
   - **Expected**: within 5 minutes of that time, an object `<prefix>/nightly-departments/<UTC>.zip` exists, and History shows Complete, with duration, size, path and empty "started by".
2. Click **Run now** twice quickly.
   - **Expected**: the second click shows "A backup is already running for this schedule".
3. Download the zip. **Expected**:
   - The two `<Collection>.json` files, `metadata.json`, attachment files, `.outline-backup/manifest.json` and `.sig` are present.
   - The manifest hashes match `sha256sum` of the extracted files.
4. Run it 2 more times.
   - **Expected**: only the 2 newest archives remain, and an unrelated object placed in the same folder (`notes.txt`) and one in a sibling folder are untouched.
5. Pause the schedule and wait past the due time.
   - **Expected**: History shows Skipped (paused) and no new object appears.
6. Stop MinIO and run 3 times.
   - **Expected**: 3 Failed entries with the provider error, no deletions, and exactly one email and one in-app notification to admins and the creator. A 4th failure sends nothing more.
7. Set `BACKUPS_MAX_ARCHIVE_SIZE=1000` and run.
   - **Expected**: Failed, with a message naming the limit, and no new object or incomplete multipart upload (`mc ls --incomplete`).
8. As V, open a collection's Overview.
   - **Expected**: "Last backed up a few seconds ago" is shown and updates without a reload after the next run. No other backup information is visible.

### S3 — Restore in place (US3, FR-026–FR-032)

1. After a successful run of a schedule containing "Runbooks":
   - delete 2 pages;
   - permanently delete one of them from the trash;
   - edit 2 other pages;
   - create 1 new page;
   - star and pin an affected page and add a mention to it elsewhere.
2. Open Runbooks → ⋯ → **Restore from backup**, pick the destination and the newest archive, then choose **Restore in place**.
   - **Expected**: progress counters update, and the summary lists updated 2, restored/created 2, skipped 0, with a link to the collection.
3. **Verify**:
   - The deleted pages are back at their **original URLs**.
   - The edited pages have a new revision by the restoring user with the archived content, which can be undone from History.
   - The new page is unchanged.
   - Star, pin and mention links resolve.
   - Unchanged images were not re-uploaded: the `attachments` row count for the team is unchanged except for the permanently-deleted page's images.
4. Change one byte inside a collection JSON in the zip, re-upload it to MinIO under the schedule folder, and restore it.
   - **Expected**: "This archive was changed after it was created", and nothing changes in the collection (check `revisions` count and `updatedAt`).
5. Upload a zip from Settings → Export → JSON via **Upload archive**.
   - **Expected**: it is labeled "Created outside Scheduled Backups" and restores in place into a collection the user manages.
6. Start two in-place restores into the same collection.
   - **Expected**: the second is refused with "A restore into this collection is already running".

### S4 — Restore as new collection (US4)

1. As A, restore an archive with **Restore as new collection**.
   - **Expected**: a new collection appears with the archived content and new page ids.
2. As a member without permission to create collections, open the dialog.
   - **Expected**: the option is not offered.

### S5 — Collection manager limits (US5, FR-033–FR-040)

1. As M, create a destination and the schedule **Litigation weekly** over Litigation and Templates.
   - **Expected**: the picker shows only collections M manages, and there is no whole-workspace option.
2. As T, open the schedule.
   - **Expected**: Templates is shown by name. Litigation is shown as "and 1 other collection" if T cannot read it.
3. As T, change the day, retention and pause state, and add a collection T manages.
   - **Expected**: each succeeds, and `events` rows record the changes.
4. As T, change the destination or folder, or remove Templates.
   - **Expected**: 403.
5. As T, call `backups.archives` for M's destination.
   - **Expected**: only `litigation-weekly/` archives are listed. Calling `backups.restore` with a key from another folder returns 403.
6. As A, turn **Collection managers can set up backups** off.
   - **Expected**: M and T no longer see Settings → Backups, `backupSchedules.list` returns 403 for them, and the schedule still runs.

### S6 — API round trip (US6)

```bash
curl -s -X POST "$URL/api/backupDestinations.create" -H "Authorization: Bearer $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"name":"IaC","provider":"minio","endpoint":"http://127.0.0.1:9000","bucket":"outline-backups","accessKeyId":"backupuser","secretAccessKey":"backupsecret123"}'
curl -s -X POST "$URL/api/backupDestinations.info" -H "Authorization: Bearer $API_KEY" \
  -H "Content-Type: application/json" -d '{"id":"<id>"}'
```

**Expected**: every non-secret field round-trips, `hasSecret` is true, `secretLastFour` is `"t123"`, and no `secretAccessKey` key appears anywhere in the JSON.

### S7 — Cloud-mode checks

Set `URL` to a cloud host in a test environment, or stub `env.isCloudHosted` in tests.

**Expected**:
- Keyless destinations are refused with "Destinations on Outline cloud need an access key".
- A `127.0.0.1` endpoint is refused even with the allowlist set.
- Hourly is rejected below Enterprise.
- Without `TeamFlag.BackupsBeta` or the `ScheduledBackups` entitlement, the feature is unavailable.

## 4. Observability checks

- With the StatsD output enabled, these appear: `outline.backups.run`, `outline.backups.run.duration_ms`, `outline.backups.archive.size_bytes`, `outline.backups.restore.duration_ms` and `outline.backups.check.failure` (FR-043).
- Search the logs for the test secret (`backupsecret123`). **Expected**: no matches (FR-042, SC-007).
