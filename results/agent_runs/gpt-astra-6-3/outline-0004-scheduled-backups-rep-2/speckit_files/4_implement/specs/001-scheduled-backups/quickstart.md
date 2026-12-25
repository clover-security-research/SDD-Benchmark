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

## Deployment and recovery

1. Keep admission closed during rollout with `BACKUPS_ENABLED=false`. Migrate PostgreSQL before deploying the API, archive readers and workers. Check that hosted billing supplies authoritative `Team.plan` values. The community implementation alone cannot enable hosted paid plans. Use comma-separated team UUIDs in `BACKUPS_ENROLLED` for beta. Verify UTC gates on February 1 and April 20, 2027.
2. Set `BACKUPS_STORAGE` as shown in .env.sample. Approve only dedicated customer accounts, exact canonical origins and buckets, and customer access key IDs. Never enroll a platform account. For bound identities, inject a dedicated CUSTOMER_ environment variable containing JSON accessKeyId, secretAccessKey and optional sessionToken. Rotate it on all replicas. No default SDK credential chain is used. HTTP needs both private and http enabled. Require a provider supporting conditional writes and conditional deletion or versioning.
3. Mount the same private directory on API and worker replicas. Set BACKUPS_STAGING to this path. Budget one archive-sized slot per staged upload, two for expansion, and three for producing a backup. Increase BACKUPS_DISK_BYTES with BACKUPS_MAX_BYTES. Allow streaming application/zip uploads through the proxy. Configure SMTP. Test check, upload, inspection and restore on a disposable workspace before enabling producers and exposing the settings page.
4. For rollback disable admission, drain running jobs and stop repeat work before reverting workers or API readers. Preserve all backup tables, the original SECRET_KEY, the encrypted per-workspace signing keys and customer objects. Restore these together from secure database recovery media. Do not generate replacement keys to verify historical archives. Restrict migration rollback to disposable test databases.
5. At GA +60 days review active schedules as a fraction of eligible hosted teams (SC-01, 20%). Track broken-link tickets for the next two quarters (SC-03, zero). At GA +90 days measure schedules among consenting installations (SC-04, 30%). Aggregate only, with no storage keys or workspace identifiers as labels.

## Implementation validation

- The disposable PostgreSQL migration applied, rolled back and reapplied. Focused tests use Node 22.23.5 and Yarn 4.18.0. For isolated S3 integration set BACKUP_TEST_ENDPOINT to a private HTTP S3rver endpoint with a disposable customer bucket and the test-only S3RVER credentials.
- SC-05 uses 300 trashed records, a separately edited page and a newer page. The PostgreSQL test checked all original URL IDs after recovery, 302 active pages, the newer navigation entry and the pre-change revision. The signed round trip separately checked fresh identities. SC-06 includes rejected foreign signing material, missing signing components, duplicate entries and hidden selection changes.
- Chromium at 375 × 760 with a fixture store and the real backup forms accepted Enter navigation among Schedules, Destinations and Restore from backup. Each section measured 375 pixels wide. This harness isolates the settings components from the application shell.
- Run `BENCHMARK_BACKUPS=true yarn test server/queues/tasks/BackupTask.test.ts` to reproduce the local ZIP streaming benchmark. Three 1 GB synthetic streams took 4.218, 4.322 and 4.308 seconds (median 4.308 seconds). A 40 GB stream at a 50 GB cap took 191.559 seconds. All four completed, with no paused samples, and peak worker RSS was 307,280 KiB. Temporary directories were removed. Repeated input bytes compressed to about 0.97 MB and 38.9 MB respectively. These measurements cover compression and signing only. The sub-5 GB median is below the SC-02 time threshold for that stage. End-to-end transfer time and the 95% production success target still require representative customer workloads.
- The focused run passed 83 tests across 15 files, including the disposable S3rver round trip, retention, signed inventory tampering, failure alerts and existing export, import and ZIP regressions. The separate benchmark was skipped in that run and executed independently as described above. Collaboration checks inspected decoded Yjs state and notification dispatch with a spy. A live session with multiple browser clients remains unverified.
