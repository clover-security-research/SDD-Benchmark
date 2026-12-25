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
