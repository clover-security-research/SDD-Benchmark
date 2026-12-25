# Validation after implementation

Use an isolated checkout with package.json-compatible Node and Yarn, disposable PostgreSQL and Redis, development and test environment files, a local mail sink and a dedicated versioned S3-compatible test bucket. Configure operator approval for the test endpoint and customer identity only. Reserve staging space per [archive limits](contracts/archive.md). Never target production.

From the repository root with development database created and environment configured, run

```sh
yarn install --immutable
yarn db:migrate
yarn dev:watch
```

In a second shell run focused regressions and proposed collocated suites against the test database.

```sh
yarn test server/queues/tasks/ExportJSONTask.test.ts server/queues/tasks/JSONAPIImportTask.test.ts server/utils/ZipHelper.test.ts
yarn test server/routes/api/backups/backups.test.ts server/queues/tasks/BackupTask.test.ts server/queues/tasks/RestoreBackupTask.test.ts
yarn tsc
```

Use isolated Vitest files for module mocks. Freeze time in scheduling tests and reload persisted rows from separate transactions. Compare responses with [RPC contract](contracts/backups.md) and [state transitions](data-model.md).

1. Create an admin, two managers with one overlapping collection, member with create rights, guest and viewer. Test hosted dates immediately before and at each boundary, hourly downgrade, self-hosted defaults and both disable switches. Verify worker and direct RPC outcomes match UI.
2. Check and save a destination with approved blank keys, then test explicit keys and blank-secret rename. Inspect network responses, audit and logs for redaction. Deny list, force timeout, precreate check file and change endpoint. Expect safe cleanup, preserved prior file and renewed authorization.
3. Schedule four collections daily at 02:00, retention 30. Seed 30 completed owned copies and unrelated objects. Remove creator, add a subpage and advance clock. Inspect ZIP and verify exactly oldest owned object disappears. Repeat with workspace scope, private and personal additions, stale scope, paused ticks, DST gap/fold and two workers racing Run now. Expect one outstanding attempt. Restart after dispatch failure to check reconciliation.
4. Force two upload failures then lower the cap for a third. Verify previous copies survive and one alert per channel reaches each eligible recipient. Repeat failure, then success with denied deletion. Check streak reset, usable archive and cleanup warning. Advance 91 days and confirm history expires independently of ownership.
5. Save URLs for 300 pages, trash or hard-delete them, edit another page and add newer children. Restore in place. Follow all URLs, undo the edit, inspect decoded collaborative state, search and open clients. Verify retained stars, pins, mentions, newer pages and reused versus restored files.
6. Repeat both modes with altered bytes, partial signatures, extra entries, duplicate paths and aggregate overflow. Revoke permissions while queued and test moved pages, URL collisions and inaccessible attachments. Compare database snapshots and file counts for zero content changes and no private identifiers in errors.
7. As overlapping manager change cadence and add a managed collection. Verify hidden selections persist and redirection fails. Observe guest Overview update live without controls. Upload manual v1 as member with no destination and verify new-only import. Select one signed collection and compare fresh IDs and counts. Omit optional bytes to verify partial summary.
8. Benchmark representative sub-5 GB workspaces and a raised-cap 40 GB fixture, recording median duration, success ratio, peak memory and temporary disk cleanup. Check release thresholds in [plan](plan.md).
