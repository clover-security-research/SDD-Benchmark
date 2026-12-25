# Quickstart: Scheduled Backups

**Feature**: `001-scheduled-backups` | **Plan**: [plan.md](./plan.md) | **API**: [contracts/api.md](./contracts/api.md) | **Archive**: [contracts/archive-format.md](./contracts/archive-format.md)

This guide describes how to prove the feature works end to end. It does not contain implementation code; implementation steps belong in `tasks.md`.

## Prerequisites

- Node.js in the range given by `engines` in `package.json`.
- Yarn, and dependencies installed with `yarn install`.
- PostgreSQL and Redis running, for example with `docker compose up -d` from the repository root (`docker-compose.yml`).
- A local S3-compatible service for testing. Any of MinIO or the test double in `server/test/mocks` works. Note its endpoint, bucket, access key and secret.
- `SECRET_KEY` set to 64 hexadecimal characters (`openssl rand -hex 32`). Archive signing depends on it.
- For the feature to be on, a self-hosted instance uses the default. On cloud-style testing, set `SCHEDULED_BACKUPS_ENABLED=true`.

Environment variables introduced by the feature (names fixed by the plan):

| Variable | Default | Purpose |
|----------|---------|---------|
| `SCHEDULED_BACKUPS_ENABLED` | `true` on self-hosted, `false` on cloud | Instance-wide switch (FR-038) |
| `SCHEDULED_BACKUPS_MAX_ARCHIVE_SIZE` | `FILE_STORAGE_WORKSPACE_IMPORT_MAX_SIZE` | Maximum archive size for runs and restores (FR-033, FR-039) |

## Setup

```bash
yarn install
yarn db:migrate
yarn build:server
yarn dev
```

The API and worker services run with `yarn dev` (the `cron`, `worker` and `web` services are included). Open the web app at the URL configured in `URL` and sign in as an admin.

### Turn scheduled backups on or off for one workspace

On the cloud service, the per-workspace flag is set by an operator. The flag is stored in the workspace preferences under `scheduledBackupsEnabled`, and the team update API does not accept it. After `yarn build:server`, run this from the repository root with the same environment as the server:

```bash
node build/server/scripts/setBackupsEnabledForTeam.js --team-id=<workspace id> --enabled=true
```

Use `--enabled=false` to turn the workspace off. Its backup routes then return `403`, its due runs do not start, and existing archives are left in place. The script only sets `true` or `false`. To remove the flag, so that the instance default applies again, clear the key in the database:

```sql
UPDATE teams SET preferences = preferences - 'scheduledBackupsEnabled' WHERE id = '<workspace id>';
```

## Validation scenarios

Each scenario lists the spec reference, the steps, and the expected outcome. Scenarios map to the user stories in [spec.md](./spec.md).

### 1. Connection check passes with four steps (US1, FR-001, FR-003)

1. Go to Settings → Backups → Destinations → New.
2. Choose a provider. Confirm the endpoint and addressing style fill in, then change the endpoint to your test endpoint. Confirm your value is kept.
3. Enter bucket and region, and the access key and secret for the test service. Save.
4. Run the connection check.

**Expected**: four steps (write, list, read, delete) each show a pass. The test object is removed afterwards.

### 2. Connection check failure shows the provider's text (US1, FR-003, SC-004)

1. Edit the destination and change the secret to a wrong value. Leave the access key unchanged. Save.
2. Run the check.

**Expected**: the failing step shows the HTTP status and the provider's response body, unchanged, truncated to the stated limit. The secret field shows only its last four characters afterwards.

### 3. Empty secret keeps the saved secret (US1, FR-006, US5)

1. Restore the correct secret, save it.
2. Edit only the folder prefix, leave the secret field empty, save.
3. Run the check.

**Expected**: the check passes. The saved secret still works.

### 4. Environment credentials with no stored key (US1, FR-004)

1. Create a destination with no access key and secret, and set the server environment variables (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION`) to valid test values. Restart the server.
2. Run the check.

**Expected**: the check passes, and the database row holds no key material for the destination.

### 5. Scheduled run writes a complete, signed archive (US2, FR-012, FR-020, FR-021, FR-019)

1. Create two collections with pages and attachments.
2. Create a daily schedule for both at a time a few minutes from now, retention 2.
3. Wait for the due time, or use Run now for an immediate check.

**Expected**: an object exists at `<prefix>/<folder>/<UTC timestamp>.zip`. Its `manifest.json` lists every other entry with a SHA-256 and a signature. The run is listed as Complete with start time, duration, archive location and size (FR-016).

### 6. Retention keeps only the newest archives (US2, FR-015, Edge Cases)

1. Run the schedule three times (Run now between runs, or change the due time).
2. Also place a file `nightly-departments/...` in the destination with a schedule named `nightly`.

**Expected**: only the two newest archives remain in the schedule's folder. The file in `nightly-departments/` is untouched.

### 7. Failure leaves no partial archive and keeps older archives (US2, FR-015, Edge Cases)

1. Stop the S3-compatible service. Run the schedule now.

**Expected**: the run is Failed with the provider's error. No new object is in the folder, and older archives are still present. Retention did not run.

### 8. Pause skips due runs (US2, FR-018)

1. Pause the schedule. Wait for a due time, or inspect the run history after a manual due-time simulation in tests.

**Expected**: a Skipped run with reason "paused" is recorded. No archive is written.

### 9. Only one run at a time (US2, FR-014)

1. Start Run now. Immediately press Run now again.

**Expected**: the second request shows the notice that a run is already in progress. Only one run row is in `running` state.

### 10. Restore as a new collection (US3, FR-025, FR-026, FR-032)

1. Open Restore from backup, choose the destination, and pick an archive (newest first, with schedule name, size and time).
2. Choose "Restore as new collection" and start.

**Expected**: progress is shown, then a summary with a link to the new collection. Page count, titles and content match the archive.

### 11. Upload a manual export (US3, FR-024)

1. Export a collection from Settings → Export → JSON. Open Restore from backup and upload that zip.

**Expected**: the dialog marks it "Created outside Scheduled Backups" and the restore proceeds. The run records verification as unverified.

### 12. Tampered archive is refused before any write (US3, US5, FR-023, SC-005)

1. Download a scheduled archive, change one byte in a page file, re-zip it, and upload it.
2. Start a restore.

**Expected**: the restore stops with "This archive was changed after it was created". The page count in the collection list is unchanged, and the run is Failed with reason `verification_failed`.

### 13. In-place restore keeps links and reports skipped pages (US4, FR-027, FR-028, SC-003)

1. Back up a collection that has at least two pages with links between them.
2. Delete half of the pages (move to trash and permanently delete one). Edit two remaining pages. Create a new page after the backup.
3. Restore in place into the same collection.

**Expected**:
- Edited pages get a new revision that holds the archived text. The revision can be reverted from history.
- Trashed pages return with their original web address. Permanently deleted pages are recreated with their original web address.
- The page created after the backup is unchanged.
- A link to any restored page resolves without edits.
- A page belonging to another collection is not read or changed, and appears in the summary as skipped.

### 14. Attachment reuse (US4, FR-030)

1. Restore in place into the collection the archive came from.

**Expected**: attachments that still exist are linked, not uploaded again. Progress shows zero uploads for them.

### 15. Access control (US5, US6, FR-013, FR-034, FR-035, SC-006)

1. As a viewer or guest, open a collection that is in a schedule.
2. As a collection manager with backups allowed, open Settings → Backups.
3. As a collection manager with backups disallowed (admin toggles "Collection managers can set up backups" off), open Settings → Backups.

**Expected**:
- Viewer or guest: "Last backed up" with a time, and no backup settings anywhere.
- Manager with the setting on: can create destinations and schedules, add only collections they manage.
- Manager with the setting off: no access to backup settings.

### 16. Failure alerts after three failures (US6, FR-017)

1. Stop the S3-compatible service and run the schedule three times.

**Expected**: after the third failure, the creator and each admin get one in-app notification and one email. No further notification until the streak resets.

### 17. Hourly restriction (FR-037)

1. On a cloud-style test instance, as a non-Enterprise workspace, try to create an hourly schedule.

**Expected**: the request is refused with a message that hourly backups need Enterprise.

## Automated checks

Run the focused tests with Vitest (AGENTS.md; avoid running the whole suite):

```bash
yarn test server/utils/backups
yarn test server/commands/backup
yarn test server/queues/tasks/RunBackupScheduleTask.test.ts
yarn test server/routes/api/backupSchedules
yarn test app/scenes/Settings/components/Backup
```

Static checks:

```bash
yarn format
yarn lint
yarn tsc
```

## Tear-down

- Delete the destinations and schedules created for testing.
- Remove the test bucket objects if the destination is shared with other data.
- Unset `SCHEDULED_BACKUPS_ENABLED` if it was set for the test.
