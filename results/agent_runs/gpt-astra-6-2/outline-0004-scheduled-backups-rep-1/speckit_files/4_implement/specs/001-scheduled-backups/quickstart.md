# Validate scheduled backups

Run these scenarios after implementation in a disposable development workspace. Use the repository’s pinned Yarn and supported Node version, Docker, a reachable S3-compatible bucket and a customer credential pair allowed to write, list, read and delete its test prefix. Configure Outline’s development environment and sign-in provider as usual. Use a separate workspace for collision tests.

```sh
docker compose up -d postgres redis
yarn install --immutable
yarn db:migrate
yarn dev:watch
```

The watch command starts the application, worker and cron services. Provision an admin, two managers with partially overlapping collections, a member allowed to create collections and a guest. Use a test clock for calendar and retention exercises. Existing focused regression suites can be run from the checkout with:

```sh
yarn test server/utils/ZipHelper.test.ts server/queues/tasks/ExportJSONTask.test.ts server/queues/tasks/base/CronTask.test.ts
```

1. **Check delivery.** In Backups settings create proposed MinIO settings with an approved reachable endpoint. Run Check and verify four successful steps and an empty test prefix. Pre-create outline-check.txt, repeat, and compare the original object bytes. Exercise provider denial and timeout. Confirm sanitized inert diagnostics, step status and a 20-second bound per attempted step. Save, read via authenticated API, edit with blank secret and rotate credentials. Check version changes only on rotation.
2. **Publish and retain.** Schedule two collections daily at 02:00, retention 30. Add a nested page with an attachment, advance through 31 successes and inspect the ZIP and paths against [archive format](contracts/archive.md). Count 30 owned archives and confirm another schedule’s archive and unrelated customer objects survive. Force upload failure and verify prior copies remain. Race Run now against a due tick, interrupt a worker and resume. Verify one active run, one final object and no duplicate notification.
3. **Exercise the clock.** Pause, advance past a due time and check for skipped history and no object. Resume. Exercise both DST transitions in America/New_York and verify one occurrence on each date. Verify pickup within five minutes, one failure notification per eligible recipient/channel on failure three, and another only after success and a new three-failure streak. Advance 91 days and confirm history expiry preserves retained archives.
4. **Recover Runbooks.** Record URLs, nested order and examples of mentions/stars/pins/bookmarks for a 300-page fixture. Back it up, trash some pages, permanently remove others, edit one and add a later sibling. Restore in place from the menu. Open all original links, inspect search and an open collaborative session, revert the recovery revision, and check the later sibling’s content and position. Compare counts and attachment bytes. Upload an ordinary Settings → Export JSON ZIP and restore as new. Verify the provenance label, fresh IDs and authorized target link.
5. **Exercise rejection before mutation.** With disposable archives change a file, remove a control, omit a listed file, add an unlisted file and exceed size/count/expanded limits. Compare document, attachment, collection and revision rows before and after each attempt. Repeat with an existing ID in the second workspace and a page moved into an unmanaged collection. Expect terminal failure and unchanged content. For a multi-collection archive verify only the chosen source is applied.
6. **Share administration.** Have one manager schedule Litigation and Templates, then let the overlapping manager add Precedents and change timing. Remove the creator, trigger a backup and inspect all three collections. Verify the second manager cannot redirect, remove Litigation, restore unauthorized content or claim an overlapping folder. Confirm a guest sees only the last success on the collection Overview. Delete the final scoped collection and verify the schedule never expands.
7. **Check deployment gates and operations.** Exercise each [RPC](contracts/api.md) with session and scoped token and compare outcomes. Disable delegation and then backups as admin. Check authorization on checks, runs and restores including pending work. Test cloud beta/GA dates, paid tiers and Enterprise hourly. On self-host set BACKUPS_ENABLED=false and restart services. Lower BACKUP_MAX_ARCHIVE_SIZE to force an explicit oversize failure. Check audit actor/IP/changed fields and metrics without credentials or customer payloads.
8. **Measure performance.** Run representative sub-5 GB workspaces, record scheduled success rate, median duration and peak worker memory/disk. Repeat a 40 GB restore with archive and scratch limits raised, and verify streaming, cleanup after cancellation and complete recovery.

## Measurement

At GA + 60 days, divide distinct active Business and Enterprise workspaces with at least one unpaused schedule by all active Business and Enterprise workspaces. At GA + 90 days, divide distinct telemetry-reporting self-hosted installations with a schedule by all distinct self-hosted installations reporting in that window. Deduplicate installation and workspace counts separately.

For each of the next two quarters, count support tickets tagged both restore and broken-link. Record affected original URLs and the release used for recovery. For scheduled reliability, count terminal scheduled successes divided by successes plus failures. Exclude manual runs and paused skips. Compute the sub-5 GB median from start to committed success for that size cohort.

## Local acceptance measurements

PostgreSQL 16, Redis, MinIO and Chromium ran against disposable workspaces. In the latest small-workspace sample, 31 of 31 scheduled backups succeeded. Median worker duration was 601 ms and the latest signed ZIP was 1,498 bytes. Retention kept 30 owned archives and both unrelated objects survived. A denied provider response was redacted and a stalled response terminated in 20.0 seconds. These figures describe the fixture and do not estimate production adoption or reliability.

At a 390 px viewport, the settings page exposed the provider and schedule forms without horizontal overflow. Starting from the collection menu, Chromium uploaded a legacy ZIP, verified the provenance label, restored it as a new collection, and opened the recovered page. A separate run selected a signed catalog archive and restored in place.

A second fixture covered two collections, a nested runbook and its attachment. After the schedule creator departed, 31 of 31 scheduled backups succeeded with a median worker duration of 369 ms. The final 2,784-byte signed archive contained the nested page and its binary. Retention kept 30 archives. Two concurrent Redis scanner jobs published one due occurrence in 2.04 seconds. Expiring a 91-day-old history row preserved its schedule and cataloged archive.

Chromium also confirmed that a guest could read the last successful backup time on a collection with an empty description, while the management API denied access. The signed binary from the two-collection fixture matched the original bytes.

The raised-limit ZIP64 fixture was 40,000,001,225 bytes with one 40,000,000,000-byte attachment. Inspection took 380.5 seconds. The background restore reverified the bytes, created one collection with one page and one attachment, and committed in 455.5 seconds. The recovered file size matched the fixture. Restore-worker peak resident memory was 247,624 KiB (242 MiB). The standalone benchmark logged optional plugin-loading warnings under the test environment. The production browser exercises used the normal web and worker services.

All 64 focused Vitest cases passed. PostgreSQL resolved the original URL IDs and matched the restored body search terms for all 300 fixture pages. The migration applied and reversed with an existing workspace. The production build, TypeScript check, formatter check and lint exited successfully. Staged-file cleanup preserved a locked file and removed it after the writing transaction released its lock.
