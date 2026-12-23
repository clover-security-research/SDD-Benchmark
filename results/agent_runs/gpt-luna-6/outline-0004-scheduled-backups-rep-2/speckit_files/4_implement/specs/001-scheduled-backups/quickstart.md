# Quickstart: Scheduled Backups Validation

This guide defines focused validation scenarios for the implementation. Run commands from the repository root after the feature has been implemented.

## Prerequisites

- Node.js and Yarn versions supported by this checkout.
- PostgreSQL and Redis configured for the Outline test/development environment.
- A test S3-compatible endpoint reachable from the Outline server. Use a disposable bucket and credentials with list, read, write, and delete permissions.
- Enable scheduled backups for the workspace and select its backup time zone. On cloud, use a plan with the required entitlement; hourly coverage requires Enterprise.

## Setup

1. Install dependencies if the checkout's lockfile or dependencies changed:

   ```bash
   yarn install
   ```

2. Apply the new database migration:

   ```bash
   yarn db:migrate
   ```

3. Start the server, worker, PostgreSQL, and Redis using the repository's normal development workflow. Configure an S3-compatible destination with an endpoint the server can reach.

## Focused test commands

Run tests after the implementation creates the corresponding files:

```bash
yarn test server/routes/api/backups/backups.test.ts
yarn test server/queues/tasks/BackupTask.test.ts
yarn test server/commands/backupRestorer.test.ts
yarn test server/models/BackupSchedule.test.ts
```

The test suite should cover authorization and validation, due-time claiming across multiple workers, S3 operation outcomes, bounded archive size, signature/hash verification before mutation, restore identity and revision behavior, and cleanup scoping. Add collocated tests if implementation uses different file names.

## End-to-end scenarios

1. **Destination connection and secret handling**
   - Create a destination with an explicit access-key pair and run its connection check.
   - Confirm write, list, read, and delete outcomes are individually returned and the temporary object is removed.
   - Read the destination through the normal UI presenter and confirm credentials are masked. Update the endpoint while omitting the secret pair and confirm the saved credentials continue to authenticate. Confirm incomplete credential pairs are rejected.
   - Repeat with no explicit key pair and verify the server's configured SDK credential provider is used.

2. **Collection-scoped schedule and full archive**
   - Create a schedule covering two collections as a manager of both. Add a document and attachment after schedule creation.
   - Trigger an immediate run, then download the archive from the configured destination.
   - Confirm both current collection exports, the newly added content, included attachment bytes, manifest hashes, signature, UTC path, successful run duration, and byte size.

3. **Workspace scope, permission, pause, and overlap**
   - Create a workspace-scoped schedule as an admin and verify it includes private collections and omits personal collections.
   - Verify a collection manager cannot create or modify workspace scope and cannot add a collection they do not manage. Verify another manager of an included collection can maintain the shared schedule.
   - Pause a schedule across its due instant and confirm a skipped history entry. Resume and confirm a later due occurrence runs. Request a second run while one is active and confirm there is still only one active run and a user-visible notice.

4. **Retention and failed archive handling**
   - Set retention to two successful archives and trigger three successful runs. Confirm only the two newest objects in that schedule folder remain and other schedule folders are unchanged.
   - Force a destination failure and exceed a test-configured small archive-size maximum. Confirm both runs fail with a readable reason, are not counted as successful archives, and do not cause unrelated object deletion.

5. **Restore-as-new and in-place identity recovery**
   - Restore a supported JSON archive as a new collection and confirm it follows the existing import progress and completion experience.
   - For in-place restore, back up a collection, edit and delete archived pages, and create a newer page. Restore in place and confirm archived page IDs and URL IDs return, the previous version of changed content remains in history, and the post-archive page is unchanged.
   - Restore with an archived attachment ID already present and with a missing attachment. Confirm the existing object is reused and the missing bytes are restored before content references them.

6. **Preflight integrity and legacy archives**
   - Change a payload file or manifest signature in a signed archive and attempt restore. Confirm verification fails before any collection/page/revision mutation.
   - Upload a supported unsigned JSON export. Confirm it is labeled as external to Scheduled Backups and remains eligible for restore-as-new.

7. **Read-only backup status and failure notifications**
   - Open a covered collection overview as a member, viewer, and guest. Confirm each sees the latest successful backup time but cannot read destination credentials, change schedules, start runs, or restore.
   - Cause three consecutive failures and confirm the creator and workspace admins receive email and in-app notifications without credential values.

## Expected outcomes

- A valid scheduled run produces a full JSON ZIP and signed manifest at the destination path described in [data-model.md](data-model.md).
- Every run is visible with start/end timing, outcome, size/path when applicable, and progress for long-running restore operations.
- Integrity failures, failed destination operations, and archive-limit failures leave workspace content unchanged and do not count against successful-archive retention.
- The full route contract and role boundaries are documented in [contracts/backup-api.md](contracts/backup-api.md).
