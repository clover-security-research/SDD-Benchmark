# Validate scheduled backups

Use this guide after implementation on a disposable Outline workspace. The [RPC contract](contracts/rpc.md) defines inputs and permissions, the [archive contract](contracts/archive.md) defines expected ZIP contents, and the [data model](data-model.md) defines durable outcomes.

## Start the development checkout

Use a supported Node version from package.json, Corepack/Yarn, Docker, the repository development environment, and a configured login provider. From the repository root start PostgreSQL and Redis, migrate the disposable development and test databases, then start web, cron, worker and collaboration services.

```sh
corepack enable
yarn install --immutable
docker compose up -d postgres redis
NODE_ENV=development yarn db:migrate
NODE_ENV=test yarn db:create
NODE_ENV=test yarn db:migrate
yarn dev:watch
```

Run db:create only if outline-test does not already exist. Sign in at the URL configured in .env.development. Provide a disposable customer-controlled S3-compatible test bucket, credentials permitting conditional object creation, list, read and safe delete, and a prefix unique to this test. For the role-based S3 check, run the worker and web server with the customer deployment role. For HTTP MinIO, configure its authorized route and custom port. Keep separate Outline file storage for normal application attachments. Capture email in a development mailbox.

Create five non-personal collections, one personal collection, an admin, two managers with one overlapping collection and a guest. Add child pages and distinct attachments in each source. Prepare one legacy ZIP through the current JSON export UI.

## Exercise the customer flows

| Scenario | Action | Expected observation |
| --- | --- | --- |
| Destination check | In Settings → Backups check an unsaved destination and then a saved one, first with the explicit pair and then using the customer role and empty pair. Put an existing outline-check.txt under the test prefix and repeat. Simulate a list failure and a stalled read separately. | Four ordered statuses, untouched pre-existing object, attempted cleanup after partial success and bounded redacted diagnostics. Stalled step ends in 20 seconds. Read-back contains only masked credentials and a drift indicator. |
| Nightly backup | Choose four collections, daily at 02:00, retention two. Add a descendant after saving. With the worker running, advance a test clock across the due interval and concurrently call Run now. Inspect history and download the authorized object using the bucket owner's tools. | One run and timestamped ZIP. Check the manifest inventory, all four trees, new descendant and attachment bytes. Fifth and personal collections are absent. Verify start, duration, size, path and Overview time. |
| Retention and alerts | Produce two more successes, leaving an unrelated object in the folder. Fail three subsequent runs with customer storage unavailable. Pause over a due slot, then resume and succeed. | Only the two newest owned successes survive the initial rotation. Failed and paused runs preserve copies. Third failure produces one email and one in-app alert per eligible recipient, with no repeat until the streak resets. |
| Shared management | As the overlapping manager edit timing, add a managed source, then attempt a destination change. Suspend the creator. Sign in as the guest. | Hidden selections survive. Redirection is denied. The next job still backs up all selected collections. Guest sees only the collection's success time. Removing all sources never switches scope implicitly. |
| Recover original URLs | Record URLs, sibling order, a bookmark, star, pin and internal mention. Back up 300 pages. Trash some and purge the rest. Rename and edit a surviving page, move another and add a later sibling. From the collection menu restore in place and follow progress. | All 300 original URLs and surviving references resolve. Undo the restored edit through revision history. Check order and later content, search results, and an already-connected editor. Reused attachments produce no second upload. |
| Selective and fresh restore | Recover one subtree from a multi-collection archive, then upload the legacy ZIP and restore as new as a member allowed to create collections. Repeat with a backup made without attachment bytes. | Only selected descendants change. The unsigned origin label, counters and final collection link appear. The fresh copy has independent IDs. Missing files are reported and existing authorized files are reused. |
| Refusal before writes | On separate signed ZIP copies change a payload, remove one manifest component, omit a payload or add an unlisted/duplicate entry. Try both modes. Seed a foreign-workspace identity collision and an unmanageable moved page for in-place trials. | Tampering yields “This archive was changed after it was created”. Conflicts disclose no inaccessible object details. Reload collections, documents, revisions and attachments and compare to their pre-request state. |
| Deployment boundaries | Disable via BACKUPS_ENABLED=false, disable the workspace preference, simulate a cloud beta exclusion and a non-Enterprise hourly request. Test an admin's explicit workspace scope after adding a private non-personal collection. | Server and worker enforce gates even for direct API calls. Eligible workspace-wide backup includes current public/private non-personal collections only. |
| Limits and calendar | Lower BACKUP_MAX_ARCHIVE_SIZE below fixture size, restart services and run. Increase it for a 40 GB fixture on a provisioned worker. Exercise spring-forward and fall-back dates in a DST zone using a deterministic test clock. | Oversize transfer fails with a size reason and leaves no published partial file. Admitted large recovery stays within the configured worker memory/scratch budget. A gap fires at the next valid time and a repeated local time fires once. |

## Focused verification

Run these existing suites for compatibility alongside the new colocated backup suites. The directory and filename patterns in the second invocation target the planned feature tests. Check that the runner discovers the new files.

```sh
yarn test server/queues/tasks/ExportJSONTask.test.ts server/queues/tasks/JSONAPIImportTask.test.ts server/utils/ZipHelper.test.ts
yarn test Backup
yarn tsc --noEmit
yarn lint
```

Exercise HTTP automation with a scoped API key using the same fixtures. For example, set OUTLINE_URL and OUTLINE_API_KEY in the test shell and compare the visible destinations with Settings → Backups.

```sh
curl --fail-with-body -X POST "$OUTLINE_URL/api/backupDestinations.list" \
  -H "Authorization: Bearer $OUTLINE_API_KEY" \
  -H 'Content-Type: application/json' -d '{}'
```

Repeat with restricted manager and guest identities. Inspect audit records for actor, request IP and allowlisted field changes. Confirm provider diagnostics, metrics and audit events contain no credentials. With separate database transactions race Run now against cron, a destination edit against a new referencing schedule, and a restore against a live edit. Interrupt a worker after upload and after restore commit, then retry. Verify a single archive or recovery, one revision per changed page and no duplicate notification. Age history past 90 days and confirm retained archives remain browsable under source permissions. Record attempts, successes, skips, durations and size for the sub-5 GB benchmark against the targets in the plan.
