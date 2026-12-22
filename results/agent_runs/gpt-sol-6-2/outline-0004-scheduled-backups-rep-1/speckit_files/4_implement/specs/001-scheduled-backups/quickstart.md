# Scheduled Backups validation guide

Run these checks after implementing the plan. Use a disposable Outline instance with PostgreSQL, Redis, and a MinIO bucket reachable through an operator-approved endpoint. Use the Node and Yarn versions from package.json, configure the checkout’s development environment, and provision test admin, overlapping collection managers and collection reader accounts.

```sh
yarn install
yarn db:migrate
yarn build
yarn dev
```

For watch mode, use `yarn dev:watch`. Run the collocated scheduled backup and restore tests by filename using `yarn test <path-to-test>`, followed by `yarn lint` and `yarn tsc`.

| Scenario | Procedure and expected result |
|---|---|
| Destination | Connect MinIO and probe saved and draft settings. Confirm all four results and temporary object deletion. Remove one permission at a time and verify safe diagnostics and per-step timeouts. Cover credential masking, partial pairs, private endpoint policy and reference-protected deletion |
| Schedule | Configure local daily recurrence with retention of 2. Trigger two requests concurrently with a due cron poll. Expect one active run. Complete three distinct runs and verify only the oldest owned archive is pruned. Add a neighboring object and deny delete to verify isolation and cleanup retry |
| Workspace and calendar | Remove the creator and run again. Expect current private and public workspace collections and no personal content. Advance a controlled clock through DST gap, fold and a paused occurrence. Verify three consecutive failures notify eligible recipients once |
| Shared management | With overlapping managers, edit cadence and add a managed collection. Deny destination, retention and archived-scope access without full authority. Verify a reader sees the timestamp and cannot browse archives |
| Identity and undo | Back up 300 nested pages with attachments. Edit, trash, hard-delete and move selected pages, and add new pages. Restore in place with authority over moved pages. Verify original URLs, attachment links, revision undo, new pages, search and collaborative reopening |
| Archive verification | Modify a payload, remove required signature metadata, exceed an extraction bound and use unsafe paths. Verify every attempt fails before workspace content changes. Upload a compatible unsigned export and restore as new. Verify the origin notice and fresh identities |
| Rollout | Exercise self-hosted disable, Cloud beta workspace gate, Cloud GA plan access and Enterprise hourly restriction in deployment fixtures |

## Fixture and measurements

Use a disposable loopback MinIO bucket for self-hosted acceptance. Set `SCHEDULED_BACKUPS_ENDPOINTS` to a JSON array containing the workspace ID, endpoint origin, region, bucket, path-style flag, approved IP addresses, and `allowHttp: true` for that fixture. Set `SCHEDULED_BACKUPS_SIGNING_KEY_ID` to the active key ID and `SCHEDULED_BACKUPS_SIGNING_KEYS` to an object mapping key IDs to 64-character hexadecimal keys. Keep old verification keys until the corresponding archives expire. For approved server credentials, add an exact `credentialRef` to the matching endpoint tuple and configure its credential pair in `SCHEDULED_BACKUPS_SERVER_CREDENTIALS`.

Run the MinIO integration scenario by setting `OUTLINE_BACKUP_TEST_MINIO_URL`, `OUTLINE_BACKUP_TEST_MINIO_USER`, and `OUTLINE_BACKUP_TEST_MINIO_PASSWORD` for the disposable fixture and running `yarn test server/queues/tasks/ScheduledBackupsCronTask.test.ts`. The test provisions and deletes its own bucket. The separate recurrence, archive integrity, destination, schedule, restore, and role tests do not require MinIO.

For SC-002, record the total attempted scheduled runs and successful runs for representative sub-5 GB workspaces. Exclude paused and active-slot skips and report the median wall time along with the sample size and archive-size range. For SC-001, report the Business and Enterprise workspace adoption ratio 60 days after GA. For SC-004, report adopting installations divided by telemetry-reporting self-hosted installations 90 days after GA. Use the rollout cohort tags to keep Cloud beta, Cloud GA and self-hosted telemetry distinct. Track restore-related broken-link support tickets using the restore tag for the two quarters after GA and record the count for SC-003.

## Local acceptance run

Validated on 2026-12-09 with Node 22.23.5, Yarn 4.18.0, PostgreSQL 16, Redis 7 and a disposable loopback MinIO server built from RELEASE.2025-04-22T22-12-26Z. PostgreSQL applied, rolled back and reapplied the scheduled-backups migration.

Two MinIO fixture runs completed all four attempted backups of a 300-page collection with a 32 MiB attachment. The archives used multipart upload. End-to-end run times were 4.046, 3.357, 4.931 and 16.458 seconds, with a median of 4.489 seconds and 4/4 successes. The retained ZIPs were 33,596,451 and 33,596,728 bytes. This is the local SC-002 sample. The test also verified retry after a denied retention deletion, kept a neighboring object, recovered the attachment from the archive, and verified all 300 original page IDs and URL IDs after restore. Production adoption, support-ticket and reliability observations remain tied to the rollout milestones above.
