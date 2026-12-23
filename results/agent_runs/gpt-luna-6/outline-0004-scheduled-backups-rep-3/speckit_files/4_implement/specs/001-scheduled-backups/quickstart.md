# Quickstart: Scheduled Backups

This guide is for implementation validation after the feature is built. It covers workspace setup, scheduled backup, retention, and both restore paths. See [data-model.md](data-model.md) and [contracts/api.md](contracts/api.md) for the persisted records and request/response contract.

## Prerequisites

- PostgreSQL and Redis running for a local Outline development instance.
- The `web`, `worker`, and cron services running, using the normal development configuration.
- An S3-compatible test bucket reachable from the Outline server. Configure a test destination with a dedicated prefix and credentials limited to that bucket/prefix.
- A workspace with backups enabled; use an admin and a collection manager, plus a member/viewer for status visibility checks.
- For self-hosted validation, set `ENABLE_SCHEDULED_BACKUPS=true` and configure `MAXIMUM_BACKUP_SIZE` to the limit the instance should enforce. The workspace preference must also enable scheduled backups.

## Start the application and apply schema changes

```bash
yarn db:migrate
yarn dev:watch
```

Expected result: migrations complete and the API, worker, and cron services start without schema or task registration errors.

## Validate the destination and schedule a collection backup

1. As an admin, create an S3-compatible destination with a dedicated test prefix and run `backupDestinations.check`.
2. Confirm the response reports write, list, read, and delete outcomes separately, including provider status/body for any failure. Confirm a successful check leaves no temporary object behind.
3. Create a schedule for one non-personal collection, with attachments enabled and retention count `2`.
4. Call `backupSchedules.run` and poll `backupRuns.info` using the returned run ID.
5. Edit the shared schedule as a manager of an included collection. Change its name or recurrence and confirm the saved settings are returned.

Expected result: the run completes with archive key, byte size, duration, and outcome. The archive is a JSON ZIP that can be opened by the existing import flow and contains the selected collection and requested attachments.

## Validate workspace scope, permissions, and overlap handling

1. Create a workspace-wide schedule as an admin; verify private collections are included and personal collections are excluded.
2. As an eligible collection manager, create a schedule for a managed collection and attempt to select an unmanaged collection; the invalid request must be rejected.
3. Request `backupSchedules.run` twice while the first run is queued or active.
4. Open an included collection as a viewer/member/guest and inspect its overview status.

Expected result: the second request is reported as ignored and does not create another active run; the overview shows only last successful backup time, and the user cannot access backup settings or archives.

## Validate archive integrity, retention, and failure handling

1. Create more than two successful backups for the retention-2 schedule.
2. Inspect the destination folder and confirm only the two newest complete archives remain under that schedule's folder; unrelated schedule prefixes are unchanged.
3. Alter a copied archive entry or manifest and request restore.
4. Use an invalid destination to force a failed run, and verify older successful archives remain.

Expected result: altered signed archives fail integrity verification before restored content changes; the invalid destination yields a recorded provider error; failed backup runs do not trigger retention deletion.

## Validate both restore modes

1. Create a backup, then edit and delete pages in the target collection and create a new page after the archive.
2. Restore in place from the archive. Inspect page IDs/URLs, revisions, page ordering, attachment links, and post-archive content.
3. Restore the same archive as a new collection.
4. Upload a legacy JSON export without a manifest and inspect its archive classification.

Expected result: in-place restore recovers deleted pages under their original IDs/URLs, records a recoverable version for changed pages, reuses/restores attachments, preserves references, and leaves post-archive pages untouched. Restore-as-new uses new identities through the existing import behavior. The legacy archive is labeled unsigned and remains restorable.

## Focused automated validation

Run the focused tests for backup configuration, recurrence, models, commands, policies, routes, storage, tasks, email delivery, collection status, and the app store. Then run type checking:

```bash
yarn test \
  app/stores/ScheduledBackupsStore.test.ts \
  app/scenes/Collection/components/Overview.test.tsx \
  server/env.test.ts \
  server/commands/scheduledBackups/scheduleRecurrence.test.ts \
  server/commands/scheduledBackups/scheduleCreator.test.ts \
  server/commands/scheduledBackups/scheduleCommands.test.ts \
  server/commands/scheduledBackups/archiveBrowser.test.ts \
  server/commands/scheduledBackups/backupRestorer.test.ts \
  server/models/BackupDestination.test.ts \
  server/policies/backup.test.ts \
  server/storage/backups/BackupStorage.test.ts \
  server/storage/backups/BackupManifest.test.ts \
  server/storage/backups/BackupArchive.test.ts \
  server/queues/tasks/DispatchScheduledBackupsTask.test.ts \
  server/queues/tasks/BackupArchiveTask.test.ts \
  server/queues/tasks/BackupFailureNotificationsTask.test.ts \
  server/queues/tasks/BackupRestoreTask.test.ts \
  server/queues/tasks/CleanupOldBackupRunsTask.test.ts \
  server/queues/tasks/ExportJSONTask.test.ts \
  server/routes/api/backupDestinations/backupDestinations.test.ts \
  server/routes/api/backupSchedules/backupSchedules.test.ts \
  server/routes/api/backupRuns/backupRuns.test.ts \
  server/routes/api/collections/collections.test.ts \
  server/emails/templates/ScheduledBackupFailureEmail.test.ts \
  server/utils/ZipHelper.test.ts
yarn tsc
```

Expected result: each targeted test passes, integrity failures demonstrate zero content mutation, competing run requests produce one active backup, the viewer status response contains only the last successful timestamp, and TypeScript reports no errors. Run the live S3-compatible steps above separately with the dedicated test destination to verify provider interoperability and object retention.
