# Quickstart: Scheduled Backups

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [backups-api.md](./contracts/backups-api.md), [archive-format.md](./contracts/archive-format.md) | **Date**: 2026-12-24

This guide shows how to run the feature locally and check that each user story works end to end. It does not repeat the API or archive details; follow the links for those. Implementation work belongs in `tasks.md`.

## Prerequisites

- Node and Yarn as used by the repository. Run `yarn install` from the repository root.
- Docker, for PostgreSQL, Redis and an S3-compatible server. The repository's `docker-compose.yml` provides PostgreSQL and Redis.
- An S3-compatible server for destinations. MinIO is the default for local checks. Start it on a port other than the Outline ports, for example `9000`, with one bucket, for example `outline-backups`.
- A local `.env` with the usual Outline settings, plus the feature settings below.

## Feature settings

| Variable | Purpose | Local value |
|----------|---------|-------------|
| `BACKUP_ENABLED` | Turns the feature on or off for the instance (FR-039) | `true` |
| `BACKUP_MAX_ARCHIVE_SIZE` | Maximum archive size written (FR-040, FR-021) | default `20GB`, or a small value such as `5MB` to test the limit |
| `BACKUP_RESTORE_MAX_ENTRIES` | Maximum zip entry count on restore (FR-031) | default `100000`; set low, such as `10`, to test the limit |
| `BACKUP_ALLOWED_ENDPOINT_HOSTS` | Allowlist for cloud endpoint restrictions (R13) | not needed on self-hosted local runs |

`SECRET_KEY` must be set. Changing it makes stored credentials and existing signatures unreadable (research R4, R5).

## Start the app

```bash
yarn db:migrate
yarn dev
```

`yarn dev` starts all services, including `cron`, which runs the schedule dispatcher (research R1). To run the dispatcher faster during local checks, use the 5-minute tick, or trigger "Run now" in the UI.

Open the app in a browser, sign in as an admin, and go to **Settings → Backups**.

## Scenario 1: Connect a destination and pass the check (User Story 1)

1. Choose **MinIO**. Confirm the endpoint is pre-filled and still editable (FR-002).
2. Enter the MinIO endpoint (for example `http://localhost:9000`), region, bucket and a folder prefix.
3. Leave the access key empty to test the server-identity path. For MinIO this is expected to fail with a provider message, because MinIO needs keys (research R2). Check that the failing step shows the HTTP status and MinIO's response text unchanged (FR-003).
4. Enter valid MinIO keys and run the check again. All four steps should pass: write, list, read, delete.
5. Save. Edit only the folder prefix and leave the secret empty. The saved secret must be kept and the change saved (FR-006).
6. Create a schedule that uses the destination, then try to delete the destination. The deletion is refused and names the schedule (FR-007).

**Expected**: Four passing steps after valid keys, provider text on failure, secret kept on edit, deletion refused while in use.

## Scenario 2: Scheduled archive with retention (User Story 2)

1. Create a schedule for one collection, daily at a time a few minutes ahead, retention `2`, attachments on.
2. Press **Run now** twice and wait for the runs to finish. Each run should show `complete`, duration, size and archive path (FR-014).
3. Press **Run now** a third time. Retention deletes the oldest archive after the third run completes, and only files in the schedule's folder are touched (FR-013).
4. Add a sub-page to the collection, then run again. The new archive should contain it.
5. Make the destination unwritable (for example, change the bucket policy or stop MinIO) and run. The run should show `failed` with the storage error, and no archive should be deleted (FR-013; User Story 2 scenario 4).
6. Pause the schedule and wait for its due time, or pick a time in the past in a test database. The run history should show `skipped` with reason "paused", and no archive should be written (User Story 2 scenario 7).
7. Press **Run now** twice quickly. The second press should show the notice that a run is already in progress (FR-012).

**Expected**: One complete archive per run, retention keeps only the newest N, failures never delete archives.

## Scenario 3: Size limit (FR-021)

Set `BACKUP_MAX_ARCHIVE_SIZE` to a small value, run a schedule on a collection larger than that value, and confirm the run fails before upload with a message stating the limit and the archive size. Confirm that nothing was uploaded to the destination.

## Scenario 4: Restore in place after deletion (User Story 3)

1. Create a collection with several pages that link to one another. Run the schedule once.
2. Permanently delete two pages, move one page to trash, edit one page, and create one new page.
3. Open the archive in the restore dialog. Choose **Restore in place** and the same collection.
4. Wait for the restore to finish. Check the summary and the link to the collection.

**Expected**
- The permanently deleted pages are back at their original URLs, and links from other pages resolve (SC-004).
- The trashed page is restored.
- The edited page shows the archived content, and its history has a new revision holding the archived version (SC-005).
- The new page is unchanged.
- Progress showed pages and attachments restored (FR-029).

## Scenario 5: Tampering and plain exports (User Story 5)

1. Download an archive from the destination. Unzip it, change one character in a page JSON file, and zip it again. Upload it through **Upload archive** and try to restore.
   **Expected**: Refused with "This archive was changed after it was created". Nothing in the workspace changes (SC-006).
2. Use an untouched archive and restore as a new collection. A new collection with new page IDs appears (User Story 5 scenario 1).
3. Export the workspace with the existing JSON export and restore that zip. It should restore and be labelled "Created outside Scheduled Backups", with its run recorded as not verified (User Story 5 scenario 3).
4. Change only the signature file in an untouched archive and try to restore. Expected: refused.

## Scenario 6: Permissions (User Stories 4 and 6)

Use three users: an admin, a collection manager of collection A, and a viewer.

1. As the manager, add a destination and a schedule for collection A. Both should save (FR-033, FR-035).
2. Make a second manager of A and confirm they can edit, pause, run and delete the schedule (FR-011).
3. Remove the creator from the workspace and confirm the schedule still runs at its due time (FR-010).
4. Turn off **Collection managers can set up backups** as admin. As the manager, confirm that destination and schedule creation are refused (FR-032, FR-033).
5. As the viewer, confirm that the Backups settings are not visible and that the collection Overview shows "Last backed up" after a successful run (FR-038, User Story 6 scenario 1).

## Scenario 7: Failure notifications (User Story 6)

Force three consecutive failures (for example, with the destination unreachable). After the third failure, the creator and workspace admins should receive an email and an in-app notification. A successful run afterward resets the count (FR-015).

## Automated checks

Unit tests are colocated with the code they test. Run them with Vitest from the repository root:

```bash
yarn test server/commands/backup
yarn test server/queues/tasks/Backup
yarn test server/utils/backup
yarn test server/routes/api/backup
```

Run the whole server project before merging:

```bash
yarn test:server
```

Static checks, as required by the repository:

```bash
yarn lint
yarn format
yarn tsc
```

The end-to-end scenarios above are the basis for a browser run with the `verify-outline` workflow, which uses a production build with its own PostgreSQL, Redis and MinIO containers. Attach screenshots and traces for Scenarios 1, 4 and 5.

## Troubleshooting

- **"Stored credentials cannot be decrypted"**: `SECRET_KEY` changed since the destination was saved. Re-enter the credentials.
- **"This archive was changed after it was created"**: the zip was altered, or `SECRET_KEY` changed since it was written and the archive has a manifest. Checksums still identify which file changed when the signature is intact.
- **Scheduled runs do not start**: confirm the `cron` service is running (`yarn dev` includes it), and that the schedule is not paused.
- **Large archives fail on disk space**: the worker needs free space for the temporary archive file while it is built (research R3).
