# Validate scheduled backups

Run these checks after implementation in a disposable development workspace. Use a Node version supported by package.json, Yarn via Corepack, Docker, Outline development environment settings, a working admin login, local attachment storage and an isolated customer bucket. Configure a customer identity binding for the bucket and an explicit endpoint grant for private MinIO. Use an authenticated S3 CLI profile for independent inspection.

```sh
corepack enable
yarn install --immutable
docker compose up -d postgres redis
NODE_ENV=development yarn db:migrate
yarn dev:watch
```

Use the repository's test database configuration for Vitest. Run the existing compatibility suites and the planned feature-specific suites as they are added.

```sh
yarn test server/queues/tasks/ExportJSONTask.test.ts server/queues/tasks/JSONAPIImportTask.test.ts server/utils/ZipHelper.test.ts
yarn tsc --noEmit
yarn lint
```

| Scenario | Procedure and expected result |
| --- | --- |
| Customer destination | Check a keyless approved bucket from Settings → Backups. Confirm four successes and no test object. Repeat with pre-existing outline-check.txt and verify its contents survive. Deny listing and simulate a timeout; inspect ordered step results and sanitized diagnostics. Read config through the RPC, rotate a complete pair and verify masked display, increased version and no returned secret. |
| Full copy | Schedule two collections daily at 02:00, add a nested page and attachment, then trigger. Try concurrent manual and cron claims against separate workers. Expect one active run, duplicate feedback, archive path, size and duration. Independently download and inspect the ZIP as below. Repeat after the creator leaves. |
| Retention and history | Set retention to two, make three successful copies, and place an unrelated object beside them. Only the oldest owned copy disappears. Reject identical and nested schedule folders. Deny upload and check that previous copies and Overview time survive. Fail three consecutive runs with an intervening skip; check one alert per eligible recipient in both channels, then verify success resets the streak. |
| Authorization | Use an admin, overlapping managers, member, viewer, guest and another workspace. Exercise both settings and RPCs. A manager may change timing and add managed scope while preserving other selections. Redirect without full authority fails. A readable collection exposes its time on Overview; guests cannot enter settings. Turn delegation off, delete the last scoped collection, pause, and disable the workspace separately. Verify scope never expands and disabled settings survive re-enablement. |
| Restore and compatibility | Save old URLs, a pin, star and mention. Back up 300 pages, edit one, trash some, permanently remove others and create newer nested pages. Restore selected source in place. Open all 300 original URLs, sample references, undo the edited page, inspect merged navigation, search and a second connected editor. Restore a legacy export as new and check origin label, fresh IDs, remapped references and result link. Repeat without binaries and verify missing-file report. |
| Invalid archive or identity | Alter one payload, remove either envelope file, add an unexpected/duplicate/unsafe entry, exceed byte budgets or supply a conflicting foreign ID. Attempt cross-team upload handle, raw key and unauthorized page move. Verify rejection before any revision, page, attachment or tree change. Check the specified integrity message on tamper. |
| Timing and release | With fake time in worker tests cross the spring gap, autumn fold, beta and GA boundaries. Assert one local occurrence, dispatch within five minutes, Enterprise-only cloud hourly and self-hosted operator override. Crash between commit and enqueue, and between upload and receipt; replay and verify one archive and one outcome. |
| Scale and telemetry | Run representative under-5-GB fixtures, record durations/sizes and compute median against three minutes. Exercise default cap and operator-raised cap for 40 GB with bounded memory and adequate scratch disk. Check audit actor/IP/field names and provider metrics contain no credentials. |

Set BUCKET, KEY and AWS_PROFILE to the test destination, recorded object key and customer CLI profile. For compatible providers configure the CLI endpoint for that profile.

```sh
aws s3api head-object --bucket "$BUCKET" --key "$KEY"
aws s3api get-object --bucket "$BUCKET" --key "$KEY" /tmp/outline-backup.zip
unzip -l /tmp/outline-backup.zip
unzip -p /tmp/outline-backup.zip manifest.json
```

Use the [archive contract](contracts/archive.md) for exact file and identity checks, the [RPC contract](contracts/backups.md) for API parity, and the [data model](data-model.md) for persistent outcomes.

## Implementation validation record

- Ran the additive migration up, down, and up on disposable PostgreSQL. Used Redis and an isolated RustFS bucket for S3-compatible operations. The independent SDK client read the customer object, and the retention test inspected the remaining receipts and objects. Also exercised a bound keyless profile, a pre-existing customer check object, redacted HTTP 403 diagnostics, owned cleanup after a failed list, and replay after losing an accepted upload response.
- Three local copies of a 300-page fixture took 748, 590, and 486 ms (median 590 ms, approximately 42 KB). In-place recovery took 2.73 seconds. The fixture verified original page and URL identifiers, edited, trashed, and missing pages, an undoable revision, and a newer branch. A browser client subsequently resolved all 300 restored URLs and the newer URL to their expected IDs and opened the same recovered editor in two tabs. These timings describe the local fixture.
- The 20,000,000,000-byte cap rejected a 40 GB attachment. With the operator cap raised, the archive writer streamed an actual 40,000,002,065-byte ZIP to disk in 224.1 seconds, with 27 MiB additional peak RSS. The scale measurement covers archive creation. The separate bucket fixture covers transport.
- Exercised an authenticated desktop browser and a 390-pixel mobile viewport, including the MinIO preset, path-style addressing, restore dialog, and schedule controls. An authenticated multipart test restored a normal version 1 JSON export as a new collection, checked fresh identities, and denied another actor the upload handle.
- Built the original revision and ran its worker alongside the upgraded worker against an isolated Redis instance. Verified that their task registries differed, the queue stayed empty with dispatch off, and the upgraded worker acknowledged a backup job after the old process stopped. The database-backed rollout rehearsal disabled new claims, enabled concurrent sweepers, measured one claim 60.019 seconds after its due time, and disabled dispatch while a claimed export drained. Keep the schema and current and former signing keys throughout rollback. The release owner must confirm that every production worker has upgraded before enabling dispatch.
- The release owner owns the 26 March 2027 freeze decision. Product Analytics owns eligible-cloud-workspace adoption on 19 June 2027 (target 20%) and reporting-self-hosted-instance adoption on 19 July 2027 (target 30%). Operations owns scheduled-run reliability and timing. Support owns restore-related link-breakage review through 20 October 2027 (target zero).
