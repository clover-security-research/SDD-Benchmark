# Quickstart: Validating Scheduled Backups

How to prove the feature works end to end. Contracts: [api.md](./contracts/api.md), [archive-format.md](./contracts/archive-format.md), [ui.md](./contracts/ui.md).

## Prerequisites

- Node (see `.nvmrc`), Yarn and Docker.
- `yarn install`, `docker compose up -d redis postgres`, `yarn db:migrate`.
- A MinIO test server and bucket:

```bash
docker run -d --name backup-minio -p 127.0.0.1:9000:9000 \
  -e MINIO_ROOT_USER=backup-test -e MINIO_ROOT_PASSWORD=backup-test-secret \
  minio/minio server /data
docker exec backup-minio mc alias set local http://127.0.0.1:9000 backup-test backup-test-secret
docker exec backup-minio mc mb local/outline-backups
```

- `ALLOWED_PRIVATE_IP_ADDRESSES=127.0.0.1` in `.env`. Leave it out for scenario 2.
- `yarn dev:watch`, signed in as an admin. The `verify-outline` skill can start an isolated instance instead.

## Automated checks

```bash
yarn test server/storage/backups
yarn test server/commands/backups
yarn test server/policies/backupSchedule.test.ts
yarn test server/routes/api/backupSchedules
yarn tsc && yarn lint
```

Expected: all pass. The full file list is in [plan.md](./plan.md#source-code-repository-root).

## Scenarios

| # | Do | Expect |
|---|---|---|
| 1 | Turn on backups. Add the MinIO destination and run Check connection | Four ticks, an unencrypted-traffic warning, and no `outline-check.txt` in the bucket |
| 2 | Repeat without the allowlist, then with `http://169.254.169.254` while `169.254.0.0/16` is allowlisted | Both refused. A listener on the address sees no request |
| 3 | Use a wrong secret | Write fails with 403 and `SignatureDoesNotMatch` |
| 4 | Point the endpoint at a plain web server | Status and content type only; no page content |
| 5 | Call `backupDestinations.info`, then check `events`, server logs and queue payloads for the secret | Never present |
| 6 | Create a schedule for two collections and choose Run now, twice quickly | One run completes, the second gives a toast. One zip with both collections, `manifest.json` and `manifest.sig` |
| 7 | Import that zip with Settings → Import → JSON | Succeeds; no "manifest" collection |
| 8 | Set retention to 1, put an unrelated file in the folder and run again | The older archive is gone and the unrelated file remains |
| 9 | Set `nextRunAt` three days back in the database | Exactly one run within a minute or two, and a future `nextRunAt` |
| 10 | Kill the worker during a run | The run becomes Failed within about 10 minutes and nothing new is listed |
| 11 | Star and pin pages, then delete some, edit one, move one, and add a child page under a restored page. Restore in place | Original URLs open, stars and pins are back, the edit is in history, and the new page is unchanged and reachable |
| 12 | As a collection manager, restore after a page moved to a collection they cannot see | That page is unchanged and listed as skipped, with no location |
| 13 | Alter the archive: edit, add, remove and duplicate a file; remove the manifest; copy an older archive over a newer name | All six are refused with the same message. Document, revision and attachment counts do not change |
| 14 | Upload a normal JSON export and restore as new | Marked as created outside, confirmation needed, and the new collection is private to the restorer |
| 15 | Keep a restored page open in two browsers during the restore | Both show the restored version and do not revert it |
| 16 | Suspend a non-admin who added a destination, then make its schedule due | Held, history says Skipped, admins notified, bucket unchanged. Confirm releases it |
| 17 | Turn the manager setting off | A manager's page and API calls are refused; the schedule still runs |
| 18 | Open a backed-up collection as a member, viewer and guest | "Last backed up …" and nothing else |

For scenario 13, use a script that rewrites the zip in a scratch directory; do not extract test archives inside the repository.

## Provider check before beta

Repeat scenarios 1, 6, 8 and 11 on Amazon S3, R2, B2, Wasabi and Google Cloud Storage. Compatibility settings in research R4 are based on known differences and have not yet been tested against these services.

## Scale check

Back up and restore 5 GB with 5,000 pages. Expect a run under 3 minutes on production-like hardware, worker memory that does not grow with archive size, and the temporary directory empty afterwards.

## Clean up

```bash
docker rm -f backup-minio
```
