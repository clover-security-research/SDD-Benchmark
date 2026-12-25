# Quickstart: Validating Scheduled Backups

Run from the repository root. See [data-model.md](./data-model.md) and [contracts/api.md](./contracts/api.md) for details.

## Prerequisites

- `yarn install`, PostgreSQL and Redis available as for normal development.
- `yarn db:migrate` (applies the three backup tables).
- Optional MinIO for end-to-end checks: `docker run -p 9000:9000 -e MINIO_ROOT_USER=minio -e MINIO_ROOT_PASSWORD=minio12345 minio/minio server /data`, then create a bucket `backups`.
- Set `BACKUP_ENABLED=true` (default) and enable **Scheduled backups** in Settings.

## 1. Automated checks

```bash
yarn test server/routes/api/backups
yarn test server/utils/backups
yarn test server/queues/tasks/BackupRunTask.test.ts
yarn test server/queues/tasks/BackupRestoreTask.test.ts
yarn test server/policies/backupSchedule.test.ts
yarn tsc && yarn lint
```

Expected: all pass. Test coverage includes permissions (US6), tamper detection (US5), SSRF refusal, secret never serialized, retention limited to own archives, idempotent restore.

## 2. Destination (US1)

1. Settings → Backups → Destinations → Add, provider MinIO, endpoint `http://localhost:9000`, bucket `backups`, keys above.
2. Check connection: four steps succeed. Use a wrong secret: the failing step shows HTTP status and body as plain text, later steps do not run.
3. Fetch the destination via API: no secret in the response, only hints and fingerprint.

## 3. Schedule and run (US2)

1. Create a daily schedule for two collections, then **Run now**. Click again: toast says a run is in progress.
2. Expect `<prefix>/<schedule>/<timestamp>.zip` in the bucket, a Complete history row, and a manifest inside the zip.
3. Set retention 1, run twice: only the oldest archive of this schedule is deleted. A manually placed file in the folder remains.

## 4. Restore in place (US3)

1. Delete several pages and edit one in a backed-up collection.
2. Restore in place from the archive: progress is visible, deleted pages return at their original URLs, the edited page has a new revision, pages created after the backup are untouched. Run the restore again: no duplicates.

## 5. Tamper and permission checks (US4, US5, US6)

1. Alter one file in a downloaded archive, re-upload, restore: stops with "This archive was changed after it was created" and nothing is written.
2. As a manager of one collection of a two-collection schedule: can change timing, cannot change destination or delete.
3. As a plain member: Backups settings absent.

## 6. Browser verification

Use the `verify-outline` skill to drive the Settings → Backups UI and capture screenshots of the destination check and restore progress.
