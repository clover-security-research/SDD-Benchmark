# Quickstart: Validating Scheduled Backups

## Prerequisites
- `yarn install`, local Postgres + Redis (`docker compose up -d`), `yarn db:migrate`.
- A local MinIO: `docker run -p 9000:9000 -e MINIO_ROOT_USER=minio -e MINIO_ROOT_PASSWORD=miniopass minio/minio server /data`; create bucket `backups`.
- `.env`: `BACKUPS_ENABLED=true`, `ALLOWED_PRIVATE_IP_ADDRESSES=127.0.0.1` (self-hosted; MinIO is on a private address).

## Automated checks
```bash
yarn test plugins/backups
yarn test server/models/BackupSchedule.test.ts server/policies
yarn lint && yarn tsc
```
Expected: schedule-time (DST), signature, prefix, access-matrix, restore-matching and API tests pass.

## Scenario walkthrough (maps to spec user stories)
1. **US1** — Settings → Backups → Destinations → Add: MinIO `http://127.0.0.1:9000`, bucket `backups`, keys above. Check connection → four ticks. Change the secret → failing step shows status and body. Edit prefix with empty secret → saved secret retained. Try deleting a destination used by a schedule → refused, schedule named.
2. **US2** — Create a daily schedule for two collections, retention 2; **Run now** three times (waiting for each). Expect objects `<prefix>/<folder>/<YYYYMMDDTHHmmssZ>.zip`, only the newest two kept, history rows with size/duration. Click Run now during a run → toast, no second run. Pause, trigger `curl -X POST localhost:3000/api/cron.hourly?token=$UTILS_SECRET` → "Skipped because paused".
3. **US3** — Back up a collection, delete all its pages (and empty trash), Collection ⋯ → Restore from backup → Restore in place. Expect pages at the same URLs, inbound links/stars work, edited pages gain a revision, newer pages untouched, existing attachments reused.
4. **US4** — Restore as new collection; upload a zip from Settings → Export → JSON, see "Created outside Scheduled Backups".
5. **US5** — Alter one byte of a file inside a stored archive (re-zip) and restore → "This archive was changed after it was created", no data changes.
6. **US6** — As a collection manager (non-admin) create destination + schedule; as co-manager edit timing; as viewer see only "Last backed up …" on the collection Overview.
7. **US7** — Set `BACKUPS_ENABLED=false`, restart: no Backups settings, `/api/backupSchedules.list` is 404, no runs start. Check the audit log for events without secrets.

Contracts: see `contracts/api.md`; entities: `data-model.md`.
