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
