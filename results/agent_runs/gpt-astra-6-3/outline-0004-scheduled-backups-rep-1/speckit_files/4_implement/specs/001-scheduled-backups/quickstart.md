# Validation after implementation

Use an isolated development checkout with a supported Node version, Yarn, configured development and test PostgreSQL databases, Redis, local mail capture and a disposable approved MinIO bucket. Configure .env from .env.sample with unique development secrets. Use two teams, an admin, two managers with partially overlapping collections, a member with collection creation rights and a guest. Keep production credentials out of fixtures.

From the repository root after implementing the planned suites, run

```sh
yarn install
yarn db:migrate
yarn build:server
yarn test server/routes/api/backups/backups.test.ts server/queues/tasks/BackupTask.test.ts server/queues/tasks/BackupRestoreTask.test.ts
yarn test server/queues/tasks/ExportJSONTask.test.ts server/utils/ZipHelper.test.ts
yarn tsc
yarn lint
yarn dev
```

Use the development web URL and keep cron and worker services running. Follow the [RPC and UI contract](contracts/backups.md) and inspect the [persisted results](data-model.md) after reload.

1. Exercise beta and GA boundaries with fake time, tier changes, self-hosted hourly, both switches and operator disable. Confirm saved settings survive. Test an approved instance identity, paired keys and blank edits. Deny listing, simulate timeouts and precreate the check object. Verify step reporting, safe cleanup, unchanged existing bytes, masked responses and paused dependency protection.
2. Schedule four departments daily at 02:00 with 30 existing successes. Remove the creator, add a nested page and file, and observe one start within five minutes. Race manual and automatic requests across workers. Test pause, resume, both DST transitions and empty deleted scope. Verify private inclusion and personal exclusion in workspace mode. Compare [ZIP contents](contracts/archive.md) and import through ordinary JSON import.
3. Fail upload and confirm all prior objects survive. Fail cleanup and confirm the next success retries only excess owned copies. Simulate three failures with an intervening skip, then a fourth and a success. Check one alert per channel per eligible recipient, streak reset, safe events, metrics and unchanged guest age until success. Verify shared edits, denied redirection, delegation revocation and history expiry without losing older retained copies.
4. Save 300 URLs, delete their pages, edit a survivor and add a new page. Restore the collection in place. Open all URLs, undo the survivor edit, verify new content and check pins, search, attachments and a connected editor. Repeat with a missing parent, omitted files and a moved restricted page. The restricted case must leave all content unchanged.
5. Alter one payload, remove signatures, duplicate entries, exceed a lowered limit and substitute another team's archive in separate attempts. Compare document and attachment rows and storage before and after each rejection. Revoke access during processing and verify honest partial counts. Restore unsigned v1 as new and one authorized collection from a mixed signed copy. Check labels, fresh identities and filtered links.
6. Benchmark repeated sub-5 GB snapshots and a raised-limit 40 GB fixture while recording disk, memory, queue delay and completion time. Compare outcomes with [plan targets](plan.md). Restart workers between upload and finalization and confirm a single archive and completion event.

## Deployment checks

Deploy the migration and compatible readers before enabling cron. Verify the deployed cloud plan resolver and beta IDs with a test tenant. Set BACKUPS_TARGETS to exact tenant, endpoint, addressing, namespace and bucket approvals. Use a dedicated empty bucket and verify conditional multipart completion and conditional deletion against a preexisting object. Schedule the minute interval on external cron installations. Verify one claim per due slot after a restart.

Keep protected database snapshots and the matching SECRET_KEY together in the recovery plan. Rehearse verification of both active and retired signing keys before rotation. Disable BACKUPS_ENABLED and drain active jobs for rollback. Keep schema, keys, reservations and archives until recovery is no longer required.

Compare non-skipped outcomes, duration and dispatch lag during rollout. Measure paid adoption at GA plus 60 days and opt-in self-hosted adoption at GA plus 90 days. Review broken-link support reports over the first two quarters. Keep tenant, object and actor identifiers out of metric labels.

## Local implementation measurements

Run BACKUP_BENCHMARK=1 yarn test server/utils/BackupArchiveWriter.test.ts to repeat the streaming fixture with one job at a time. The 1 GiB case wrote in 5.110 s and verified by 8.219 s, with 1,045,787 temporary bytes and 276,184 KiB peak process RSS. The raised-limit 40 GiB case wrote in 221.155 s and verified by 378.518 s, with 41,747,116 temporary bytes and 281,076 KiB peak RSS. Both attempts succeeded with no skips. Keep the default concurrency at one per worker and provision disk for incompressible input at the configured maximum per active job.

These synthetic zero-filled streams exercise hashing, compression, signing and verification. The smaller sample was below the SC-002 three-minute target. Two local successes cannot establish a production median or 95% success rate. Measure actual dispatch lag against FR-011’s five minutes and include network transfer and retries in the rollout measurements. Browser checks used the settings and recovery components with fixture data at 375 and 1152 pixels.
