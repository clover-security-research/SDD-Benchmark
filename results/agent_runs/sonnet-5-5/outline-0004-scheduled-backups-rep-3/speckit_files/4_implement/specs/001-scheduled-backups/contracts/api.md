# Contracts: Scheduled Backups API

All endpoints are RPC style `POST /api/<resource>.<action>` under the existing API router, authenticated, validated by `schema.ts` (zod), responses built by presenters. Standard envelope `{ data, policies, pagination? }`. Errors use `server/errors.ts`. Rate limited: `backupDestinations.check`, `backups.restore`, `backups.archives` (and `backupSchedules.run`). Not available (404 `feature disabled`) when `BACKUP_ENABLED` is false or the team preference is off.

Routes are `AuthenticationType.APP` or `API`, except destination/secret-changing routes accept both (secret is write-only either way).

## Destinations

| Endpoint | Body | Result |
|---|---|---|
| `backupDestinations.list` | pagination | destinations (non-secret) |
| `backupDestinations.info` | `id` | destination |
| `backupDestinations.create` | name, provider, endpoint?, region, bucket, prefix?, forcePathStyle?, accessKeyId?, secretAccessKey?, skipCheck? (admin only) | destination |
| `backupDestinations.update` | id + any fields; empty/absent `secretAccessKey` keeps the saved one | destination. If endpoint, bucket or credentials change, check is re-run and failure returns 400 with steps unless admin sets `overrideCheck`. |
| `backupDestinations.delete` | id | 400 listing schedule names when in use |
| `backupDestinations.check` | either `id` or unsaved settings (same fields as create) | `{ steps: [{ step: write\|list\|read\|delete, ok, status?, body? }] }`, stops at first failure, 20 s per step |

Destination representation (never contains the secret):

```json
{ "id": "...", "name": "...", "provider": "r2", "endpoint": "...", "region": "auto",
  "bucket": "...", "prefix": "outline/", "forcePathStyle": true,
  "accessKeyIdHint": "…AB12", "secretHint": "…9xYz", "secretFingerprint": "a1b2c3d4e5f60718",
  "useServerCredentials": false, "lastCheck": {}, "createdById": "...", "createdAt": "..." }
```

## Schedules

| Endpoint | Body | Result / rules |
|---|---|---|
| `backupSchedules.list` / `.info` | pagination / `id` | schedule with `lastRun`, `nextRunAt`, `canUpdate`, `canUpdateSensitive` via policies |
| `backupSchedules.create` | name, collectionIds (empty = whole workspace, admin only), destinationId, prefix?, frequency, hour?, minute?, dayOfWeek?, timezone?, retention, includeAttachments | schedule. Managers only see/select collections they manage. Hourly requires plan feature on cloud. |
| `backupSchedules.update` | id + fields | Field-level authorization per matrix. Refused fields return 403. |
| `backupSchedules.pause` / `.resume` | id | schedule |
| `backupSchedules.run` | id | `{ data: run }`, or 200 with `{ alreadyRunning: true }` when a run is active (client shows a toast) |
| `backupSchedules.delete` | id | requires manage-all or admin |

## Runs and archives

| Endpoint | Body | Result |
|---|---|---|
| `backupRuns.list` | scheduleId?, type?, pagination | runs, newest first (90-day window) |
| `backupRuns.info` | id | run incl. restore progress and summary |
| `backups.archives` | destinationId, scheduleId?, pagination | archives `{ path, size, createdAt, scheduleName, signed }` newest first, filtered per FR-024 |
| `backups.upload` | multipart zip (existing attachment upload flow with `preset: backupUpload`) | `{ uploadId, signed, manifestSummary }` after verification |
| `backups.restore` | source `{ destinationId, path }` or `{ uploadId }`, mode `newCollection` or `inPlace`, `targetCollectionId?`, `confirmUnsigned?` | `{ data: run }` (type=restore, queued) |

Restore errors: `This archive was changed after it was created` (tamper, wrong workspace, extra/missing file), `archive can no longer be verified` (signing key changed, hint for admin unsigned restore), size and entry-limit errors, 403 for unsigned archives from a destination for non-admins.

## Collection addition

`collections.info` and `collections.list` presenters add `lastBackedUpAt` (nullable) for readers.

## Websocket events

`backupRuns.update` (progress, state) delivered to the initiator and, for schedule runs, to collection viewers' channels for `lastBackedUpAt` via `collections.update`.

## Audit events

`backupDestinations.create|update|delete`, `backupSchedules.create|update|delete|run`, `backupRuns.restore`. `changes` allowlist excludes `secretAccessKey`.

## Archive manifest contract

```json
{ "manifestVersion": 1, "workspaceId": "...", "scheduleId": "...", "runId": "...",
  "createdAt": "2026-12-24T02:00:00.000Z",
  "files": [{ "path": "Runbooks.json", "sha256": "…", "size": 1234 }],
  "signature": "hex hmac-sha256 of canonical JSON without `signature`" }
```

Archive path: `<destination prefix>/<schedule prefix or slug>/<YYYYMMDDTHHmmssZ>.zip`.

## Environment

`BACKUP_ENABLED` (boolean, default true), `BACKUP_MAX_ARCHIVE_SIZE` (bytes, default 20 GB).
