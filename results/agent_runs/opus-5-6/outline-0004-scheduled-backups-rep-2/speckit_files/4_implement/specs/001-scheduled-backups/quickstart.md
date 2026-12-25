# Quickstart: Validating Scheduled Backups

Scenarios that prove the feature works end to end. Contracts: [API](./contracts/api.md), [archive format](./contracts/archive-format.md), [configuration](./contracts/configuration.md), [UI](./contracts/ui.md). Fields: [data model](./data-model.md).

## Prerequisites

- Node and Yarn at the versions in `package.json`, then `yarn install`
- Docker, for PostgreSQL, Redis and MinIO
- `yarn db:migrate`

Start a storage service to act as the customer's bucket:

```bash
docker run -d --name backup-minio -p 9000:9000 -p 9001:9001 \
  -e MINIO_ROOT_USER=backup -e MINIO_ROOT_PASSWORD=backup-secret \
  minio/minio server /data --console-address ":9001"
docker run --rm --network host --entrypoint sh minio/mc -c \
  "mc alias set b http://127.0.0.1:9000 backup backup-secret && mc mb b/team-backups"
```

Run Outline with `ALLOWED_PRIVATE_IP_ADDRESSES=127.0.0.1/32`. For browser checks, use the repository's `verify-outline` skill, which starts an isolated instance; pass this variable to its server and use an address for MinIO that the server can reach.

## Automated checks

```bash
yarn test shared/utils/backupSchedule.test.ts
yarn test server/utils/backups
yarn test server/commands/backups
yarn test server/policies/backup.test.ts
yarn test server/routes/api/backupDestinations
yarn test server/routes/api/backupSchedules
yarn test server/routes/api/backupRestores
yarn tsc && yarn lint
```

Expected: all pass. Tests use a small in-process S3 stub over HTTP, not a mocked SDK, so address filtering, redirects and error parsing are really exercised.

## Scenarios

### 1. Connect storage (Story 1)

1. As an admin, add a MinIO destination at `http://127.0.0.1:9000`, bucket `team-backups`, prefix `outline`.
2. Check connection. **Expect** four ticks and no `outline-check.txt` left in the bucket.
3. Use a wrong secret. **Expect** the write step fails with 403 and `SignatureDoesNotMatch`; the rest show Not run.
4. Restart without `ALLOWED_PRIVATE_IP_ADDRESSES` and check again. **Expect** "This address is not permitted" and no request in MinIO's log.
5. Call `backupDestinations.info`. **Expect** `hasSecret: true` and no secret.
6. Change the endpoint with an empty secret. **Expect** 400 from both update and check.

### 2. Back up and keep the right number (Story 2)

1. Create a daily schedule for two collections, retention 2. Run now three times, waiting for each.
2. **Expect** two archives in `outline/<folder>/`, three completed runs, and any unrelated zip you put in that folder untouched.
3. Run now twice quickly. **Expect** the second gives 409 and a toast.
4. Set `nextRunAt` to a past time in the database. **Expect** one run within about a minute.
5. Stop MinIO and run three times. **Expect** three failures, no archive deleted, one email and one in-app notification per recipient.
6. Kill the worker during a run. **Expect** the run becomes Failed (interrupted) within about 6 minutes and a new run can start.

### 3. Restore in place (Story 3)

1. Back up a collection with nested pages, an attachment and links between pages. Star and pin one page.
2. Move some pages to the trash, permanently delete another, edit a third in two open browsers, and add a new page.
3. Restore in place. **Expect** original addresses open; the edited page updates in both browsers and has the earlier edit in its history; the new page is unchanged and still listed; the attachment is reused.
4. Repeat the restore. **Expect** every archived page is counted as unchanged and no revisions are added.
5. Kill the worker halfway, then restore again. **Expect** no duplicates and no page missing from the sidebar.

### 4. Refuse changed archives (Story 3, SC-006)

For a copy of an archive, separately: edit a page, add a file, remove a file, rename a file, add a duplicate entry, remove the manifest, remove the signature, and rename the zip to another time. Put each in the schedule's folder and restore it.

**Expect** each is refused with "This archive was changed after it was created", and row counts for documents, revisions and attachments do not change.

### 5. Delegation (Story 4, SC-007)

With two members who share one of two collections, go through the permission summary in the [spec](./spec.md#permission-summary). **Expect** every refused case gives 403 from the API as well as being absent from the UI. In particular:

- Archives of other collections are neither listed nor restorable by key.
- Schedules show a count for collections the person cannot read.
- Suspending the member who added a destination stops the next run as Skipped (held) and notifies admins; Confirm lets it continue.

### 6. New collection and uploads (Story 5)

1. Restore a scheduled archive as a new collection. **Expect** new addresses, a private collection, and the original unchanged.
2. Upload a Settings → Export → JSON zip. **Expect** the outside label, a required confirmation, and authorship by the person restoring.
3. As another member, open `/api/attachments.redirect?id=<upload id>`. **Expect** 403.
4. Upload an archive from a second workspace. **Expect** only the new collection mode is offered.

### 7. Last backed up (Story 6)

Keep a collection Overview open while its schedule runs. **Expect** the time updates without reloading, and nothing is shown in a public share of the collection.

## Performance

Generate a workspace with 5,000 pages and 5 GB of attachments. **Expect** a run in under 3 minutes with MinIO on the same network, and worker memory that does not grow with attachment size. Restore 300 permanently deleted pages in place; **expect** all 300 at their original addresses.

## Clean up

```bash
docker rm -f backup-minio
```
