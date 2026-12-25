# Quickstart: Validating Scheduled Backups

How to prove that the feature works once it is built. Payloads are in [contracts/api.md](./contracts/api.md), the archive in [contracts/archive-format.md](./contracts/archive-format.md), and rules in [data-model.md](./data-model.md).

## Prerequisites

- Node.js as required by `package.json`, dependencies from `yarn install`, PostgreSQL and Redis.
- For the scenarios below, a MinIO server:

```bash
docker run -d --name outline-minio -p 127.0.0.1:9000:9000 -p 127.0.0.1:9001:9001 \
  -e MINIO_ROOT_USER=outline -e MINIO_ROOT_PASSWORD=outline-secret \
  minio/minio server /data --console-address ":9001"
docker exec outline-minio sh -c \
  'mc alias set local http://127.0.0.1:9000 outline outline-secret && mc mb local/backups'
```

- In `.env`: `ALLOWED_PRIVATE_IP_ADDRESSES=127.0.0.1`

```bash
yarn db:migrate
yarn dev:watch
```

- Three users: **Ada** (admin), **Priya** (member, manages Litigation and Templates) and **Tom** (member, manages Templates only).

## Automated checks

```bash
yarn test shared/utils/backupSchedule.test.ts
yarn test server/storage/backups
yarn test server/models/helpers/BackupArchiveReader.test.ts
yarn test server/commands/backupRestorer.test.ts
yarn test server/routes/api/backupDestinations
yarn test server/routes/api/backupSchedules
yarn test server/routes/api/backups
yarn tsc && yarn lint
```

Tests that must exist, because review alone will not catch a mistake there:

| Area | Must prove |
| ---- | ---------- |
| Addresses | Private, loopback and link-local addresses are refused when saving, checking, running and restoring, including after a DNS change and through a redirect |
| Secrets | A known secret does not appear in any response, event, log line, notification or stored error |
| Permissions | Every row of the spec's permissions table, for admin, manager, member, viewer and guest, through the API |
| Other workspaces | An archive with another workspace's page and attachment ids reads, changes and reveals nothing there |
| Tampering | Each change listed under scenario 5 is refused and no row is written |
| Clock changes | One run per local day, in zones with skipped and repeated hours, and across a missed week |
| Concurrency | Two dispatchers create one run; two Run now requests start one; a late worker cannot overwrite a failed run |
| Restore | Repeating a restore creates no page, revision or attachment |
| Existing import | A backup archive imports through the existing JSON import, and an export of a collection called "manifest" still does |

## Scenario 1: Connect storage (User Story 1)

1. As Ada, open Settings → Backups → Destinations and add MinIO: endpoint `http://127.0.0.1:9000`, bucket `backups`, prefix `outline`.
2. Choose **Check connection**. **Expect** four ticks, a warning about `http`, and no `outline-check…` file in the bucket.
3. Enter a wrong secret and check. **Expect** `SignatureDoesNotMatch` with status 403.
4. Save, reload and read it with `backupDestinations.info`. **Expect** `hasSecret: true` and no secret.
5. Change only the endpoint. **Expect** a request to enter the secret again.
6. Remove `ALLOWED_PRIVATE_IP_ADDRESSES`, restart and check. **Expect** an explanation and no request in MinIO's log.

## Scenario 2: Scheduled run and retention (User Story 2)

1. Create a daily schedule for two collections, due in two minutes, with retention 2.
2. **Expect** a run to start within 10 minutes and an archive at `outline/<folder>/<time>.zip`.
3. Put `keep.txt` and a zip of your own in the folder. Choose **Run now** twice more. **Expect** two archives by Outline, and your files unchanged.
4. Choose **Run now** twice quickly. **Expect** one run and a message.
5. Stop MinIO and run three times. **Expect** three failed runs with the error, one email and one notification, and no archive deleted.
6. Start a run with a large attachment and kill the worker. **Expect** the run to be Failed after about 5 minutes, no incomplete upload (`mc ls --incomplete`), and the next run to work.
7. Delete the only collection of a schedule and run it. **Expect** a failure that names the problem, not a backup of the workspace.

## Scenario 3: Restore in place (User Story 3)

1. Back up a collection with 300 nested pages, links between them and attachments. Note some URLs.
2. Delete most pages, edit one, move one to a collection Tom manages, and add one.
3. As Priya, restore in place. **Expect** a preview that matches these changes, then progress, then a summary.
4. **Expect**: old URLs work; the edited page has the archived text and its previous text in history; the added page is still there; the moved page is unchanged and reported as skipped, because Priya does not manage it.
5. Keep a restored page open in a second browser during another restore. **Expect** it to update without a reload.
6. Restore again. **Expect** every page to be unchanged, with no new revisions.
7. **Expect** no notification or email for individual pages.

## Scenario 4: Collection managers (User Story 4)

1. As Priya, create a schedule for both collections. As Tom, change its time, pause, resume and run it. **Expect** success.
2. As Tom, change its destination, or add a collection he can only read, in the UI and through the API. **Expect** refusal.
3. As Tom, list the archives. **Expect** only archives with Templates, showing only Templates.
4. As Ada, turn off the managers setting. **Expect** that Priya and Tom lose access and the schedule still runs.
5. Suspend Priya. **Expect** "Needs review" and a notification to Ada within about an hour, once.

## Scenario 5: Changed archives (User Story 5)

Take an archive from the bucket and make one change at a time: edit a file, add one, remove one, repeat a path, remove `manifest.json`, remove `manifest.sig`, remove both, and replace it with another valid archive. Put each back at the original path and try to restore it.

**Expect** each to be refused, a `backupRuns.verification_fail` event, and no new or changed page. Then upload a zip from Settings → Export. **Expect** "Created outside Scheduled Backups" and a required confirmation.

## Scenario 6: Remaining stories

- **New collection**: restore as new from a destination and from a file. **Expect** a private collection with new ids, and the original pages still showing their attachments.
- **Overview**: with the collection open as a viewer, complete a run. **Expect** the time to update, and nothing on a public share.
- **As code**: replace the secret in the UI and read the destination through the API. **Expect** a new `secretChangedAt` and no secret.

## Before release

| Check | Target |
| ----- | ------ |
| Amazon S3, R2, B2, Wasabi, Google Cloud Storage and MinIO: check, back up, prune, restore | All pass |
| Archive above 5 GB, and a 40 GB restore in place with the cap raised | Completes; memory stays flat |
| 5,000 archives in one destination | The list opens in a few seconds |
| 100 schedules due in the same minute | 99% start within 10 minutes with the planned workers |
| Workspace under 5 GB | Median run under 3 minutes |
| New admin connects a bucket and creates a schedule | Under 5 minutes |

The `verify-outline` skill starts an isolated production build for browser checks. It must be given a MinIO container and `ALLOWED_PRIVATE_IP_ADDRESSES`.
