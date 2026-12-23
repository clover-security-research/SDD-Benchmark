# Scheduled Backups Validation Guide

This guide describes end-to-end validation after implementation. It uses the repository’s existing server test support and Vitest commands; it does not add or run tests as part of the planning step.

## Prerequisites

- Node.js and Yarn versions supported by this checkout.
- PostgreSQL and Redis available using the normal Outline test configuration.
- A migrated test database.
- For a provider-backed manual smoke check, an isolated S3-compatible test bucket with credentials permitted to write, list, read, and delete beneath a test prefix. Do not use a production bucket.
- A configured backup manifest signing key and, for key-rotation validation, both current and previous verification keys.

## Prepare the application

```bash
yarn install
yarn db:migrate
```

Expected result: dependencies are available and the backup destination, schedule, run, restore, and required index migrations apply successfully.

## Validate destination setup and connection checks

Run the destination route and adapter test files once implemented:

```bash
yarn test server/routes/api/backups/backups.test.ts
yarn test server/models/helpers/BackupStorage.test.ts
```

Expected outcomes:

- Valid S3-compatible settings are saved with encrypted credentials; list/presenter responses mask credential values.
- Updating a destination with empty secret fields preserves the saved credentials.
- A connection check reports write, list, read, and delete outcomes and applies a 20-second timeout per step.
- A simulated provider failure returns its status and body to the caller without placing those details in activity data or logs.
- A destination with dependent schedules cannot be deleted.

For a real endpoint smoke check, create a destination through the authorized backups settings UI, run Check connection, and confirm the temporary probe object is deleted after success.

## Validate scheduled backup and retention

Run schedule, dispatcher, and JSON archive tests once implemented:

```bash
yarn test server/models/BackupSchedule.test.ts
yarn test server/queues/tasks/BackupScheduleDispatcherTask.test.ts
yarn test server/queues/tasks/ScheduledBackupTask.test.ts
```

Expected outcomes:

- Selected-collection runs include pages and sub-pages that exist at execution time; workspace scope includes private collections and excludes personal collections.
- Local timezone, weekly weekday, and hourly minute semantics produce the expected UTC due time.
- Paused schedules record skipped runs; resume returns the schedule to future dispatch.
- Manual run during an active run is reported as already running and does not enqueue a second worker.
- Successful output is a readable JSON export ZIP with a signed manifest and checksum for every other entry.
- Retention removes only the oldest archives beneath that schedule’s prefix and does not delete another schedule’s objects.
- An archive above the configured maximum fails clearly and leaves previous archive objects intact.

## Validate integrity checks and restore

Run archive and restore operation tests once implemented:

```bash
yarn test server/models/helpers/BackupArchive.test.ts
yarn test server/commands/backupRestore.test.ts
yarn test server/queues/tasks/BackupRestoreTask.test.ts
```

Expected outcomes:

- Changing a manifest signature or an entry checksum rejects restoration before any content mutation.
- Malformed, truncated, over-entry-count, over-expanded-size, or over-total-size archives fail during preflight.
- A standard JSON export without a signed manifest is labeled external and remains eligible for supported restore modes.
- Restore into a new collection follows existing import behavior and assigns new page identities.
- In-place restore recreates deleted pages with archived IDs and URL IDs, creates recoverable versions for existing archived pages, preserves references and attachment reuse, and leaves pages created after the archive unchanged.
- Restore progress includes pages and attachments and ends with a summary and authorized collection link.
- A manager cannot view or restore content from a collection they cannot access, even when it shares a schedule or archive with their collection.

## Validate history, notifications, and client views

Run route and app tests once implemented:

```bash
yarn test server/routes/api/backups/backups.test.ts
yarn test app/scenes/Settings/Backups.test.tsx
```

Expected outcomes:

- Run history shows time, duration, location, size, status, and safe failure details for its retention window.
- Three consecutive failures notify the schedule creator when active and workspace admins through email and in-app notification; skipped and successful runs do not increment the failure streak.
- Collection overview displays last successful backup time to authorized members, viewers, and guests, with no backup settings or archive access.
- Destination, schedule, run, and restore events include actor/IP and non-secret changed fields only.

Finally, run focused static checks for the touched code:

```bash
yarn tsc
yarn lint
```

Expected result: type checking and linting complete without errors.
