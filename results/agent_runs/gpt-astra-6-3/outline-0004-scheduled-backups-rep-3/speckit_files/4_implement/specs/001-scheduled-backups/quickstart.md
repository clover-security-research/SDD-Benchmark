# Validation after implementation

Use a disposable Outline development checkout with supported Node and Yarn, configured development and test environments, PostgreSQL, Redis, a signed-in admin and a separate customer MinIO bucket. Configure the proposed operator endpoint grants for the exact test host, private range and HTTP if needed. Use a dedicated customer pair. Keep application storage separate. Start from migrated test fixtures and a fresh development database.

```sh
yarn install --immutable
yarn db:create
yarn db:migrate
yarn build
yarn dev
```

In another shell run focused tests including the proposed feature suites.

```sh
yarn test server/queues/tasks/ExportJSONTask.test.ts server/queues/tasks/JSONAPIImportTask.test.ts server/utils/ZipHelper.test.ts
yarn test server/routes/api/backups/backups.test.ts server/queues/tasks/BackupSweepTask.test.ts server/queues/tasks/BackupTask.test.ts server/queues/tasks/BackupRestoreTask.test.ts
yarn tsc
yarn lint
```

Use [RPC and UI](contracts/api.md), [ZIP](contracts/archive.md) and [state rules](data-model.md) as expected results. Exercise timing with a controlled clock in Vitest.

1. Toggle operator, beta, GA, plan and workspace gates around both rollout dates. Try direct calls as guest and disabled manager. Verify no writes, retained configuration and independent upload rights when delegation alone is off.
2. Check a destination using an explicitly assigned default identity and empty fields. Inspect all four results and empty bucket. Repeat with a preexisting sentinel, timeout, denied redirect and changed endpoint. Confirm sentinel integrity, safe cleanup, masked responses and no secrets in logs or events.
3. Schedule four collections daily at 02:00. Add a nested page and file, remove creator and wait for the due sweep. Download externally and run `unzip -t copy.zip` and `unzip -l copy.zip`. Inspect JSON and manifest for correct scope and no unrelated private or personal records. Check 31 successes with keep 30, an unrelated object, failed cleanup and next-success retry. Delete schedule and verify objects remain.
4. Race two sweeps and Run now in separate transactions. Expect one object. Test pause, manual while paused, queue restart, missed slots, deleted final selection, and America/New_York spring 02:30 and autumn 01:30. Expect 03:00 and first 01:30 respectively.
5. As manager of Templates and Precedents, retime a mixed Litigation/Templates schedule and add Precedents. Verify hidden scope survives, redirection and unauthorized recovery fail. Follow success with three failures and a fourth. Check exactly one email and in-app alert per eligible recipient at three, unchanged guest freshness and 90-day history expiry independent of retention.
6. Restore a signed 300-page fixture after deletion, rename, move and unrelated addition. Verify all original URLs, sampled mentions, stars, bookmarks, pins, undo, unchanged file reuse, missing-file reporting, search and a connected editor. Compare persisted state after reload. Import ordinary v1/v2 as new and verify warning and fresh IDs.
7. Alter a payload, signature or inventory, remove signing entries from known copies, introduce duplicate paths or exceed expanded limits. Try both modes and revoke permissions while queued. Compare database rows and attachment storage before and after each rejection. Expect zero content changes.
8. Benchmark representative sub-5 GB runs and record median, peak memory and success rate. Cross the default 20 GB cap and verify abort without publication. Raise the cap above 40 GB and repeat with sufficient disk and bucket quota.
