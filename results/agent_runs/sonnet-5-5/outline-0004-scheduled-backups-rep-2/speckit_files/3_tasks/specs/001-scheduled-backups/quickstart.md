# Quickstart: Validating Scheduled Backups

## Prerequisites
- `yarn install`, Postgres and Redis running, `yarn db:migrate`.
- A MinIO container for local validation, for example `docker run -p 9000:9000 minio/minio server /data` with a bucket `outline-backups`.
- Self-hosted dev instance with `ALLOWED_PRIVATE_IP_ADDRESSES=127.0.0.1` so a loopback MinIO endpoint is accepted.

## Automated checks
```bash
yarn test plugins/backups/server/helpers/ScheduleHelper.test.ts
yarn test plugins/backups/server/helpers/ArchiveManifest.test.ts
yarn test plugins/backups/server/api/backupDestinations.test.ts
yarn test plugins/backups/server/api/backupSchedules.test.ts
yarn test plugins/backups/server/tasks/RunBackupTask.test.ts
yarn test plugins/backups/server/tasks/RestoreInPlaceTask.test.ts
yarn tsc && yarn lint
```

## Manual scenarios (map to spec stories)
1. **Destination (US1)**: Settings → Backups → add MinIO destination, press Check connection, expect four passes and no leftover file. Use a wrong key and expect the HTTP status and body on the failing step.
2. **Schedule and run (US2)**: Create a daily schedule for two collections, Run now, expect an archive at `<prefix>/<folder>/<UTC timestamp>.zip` and a Complete history row. Press Run now again mid-run and expect the notice.
3. **Retention**: Set retention 2, run three times, expect the oldest archive removed and sibling folders untouched.
4. **Restore in place (US3)**: Delete several pages and edit others, restore in place; deleted pages return at the same URLs, edited pages get a new revision, new pages untouched, stars and pins work.
5. **Tamper check (US4)**: Alter one byte in an archive and restore; expect "This archive was changed after it was created" and no writes.
6. **Upload and new collection (US5)**: Upload a Settings → Export → JSON zip and restore as a new collection, labeled "Created outside Scheduled Backups".
7. **Roles (US6)**: Toggle Collection managers can set up backups off, confirm the non-admin sees nothing and APIs return 403; confirm viewers see only "Last backed up".

Expected: all automated tests pass; scenarios behave as listed. Contracts: [contracts/api.md](./contracts/api.md). Data: [data-model.md](./data-model.md).
