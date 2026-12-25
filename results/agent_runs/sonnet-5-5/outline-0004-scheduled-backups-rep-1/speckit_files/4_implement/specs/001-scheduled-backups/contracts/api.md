# API Contracts: Scheduled Backups

Conventions follow Outline's RPC API: `POST /api/<resource>.<action>`, JSON body, `authenticated()` middleware, zod schemas in `plugins/backups/server/api/schema.ts`, presenters for responses, `AuthenticationType.APP` plus API-key where noted. All endpoints return 404/403 when backups are unavailable (operator flag, workspace flag, plan) and are scoped to `ctx.state.auth.user.teamId`. Secrets are never present in any response (FR-008).

Common error shapes: `{ ok:false, error, message }` as elsewhere (`ValidationError` 400, `AuthorizationError` 403, `NotFoundError` 404, `RateLimitedError` 429).

## Destinations

### `backupDestinations.list` (pagination)
Returns all team destinations for admins and, if `CollectionManagersCanBackup`, collection managers. Item:
```json
{ "id":"uuid","name":"","provider":"s3","endpoint":"","region":"","bucket":"","prefix":"","forcePathStyle":true,
  "accessKeyIdHint":"…ABCD","hasSecret":true,"secretFingerprint":"a1b2…","lastCheckAt":null,"lastCheckResult":null,
  "createdById":"uuid","createdAt":"","updatedAt":"" }
```
### `backupDestinations.info` `{id}` → one item.
### `backupDestinations.create`
Body: `name, provider, endpoint, region, bucket, prefix?, forcePathStyle, accessKeyId?, secretAccessKey?`. Errors: invalid prefix, blocked endpoint, own-bucket, missing keys when required.
### `backupDestinations.update` `{id, …fields}`; empty/omitted `secretAccessKey` keeps the stored secret. Admin or creator only.
### `backupDestinations.delete` `{id}` → 400 `{message, schedules:[{id,name}]}` if used. Admin or creator only.
### `backupDestinations.check` (rate-limited)
Body: `{id}` or full settings (unsaved; with optional `id` to reuse a saved secret). Response:
```json
{ "data": { "ok": false, "steps": [
  {"name":"write","ok":true},{"name":"list","ok":true},
  {"name":"read","ok":false,"status":403,"body":"<plain text ≤2KB>"},{"name":"delete","ok":false,"skipped":true}] } }
```
Each step ≤20 s. Body is plain text, truncated, credentials redacted.

## Schedules

Item: `{id,name,destinationId,folderPrefix,folder,frequency,hour,weekday,retention,includeAttachments,allCollections,collectionIds,paused,nextRunAt,lastRunAt,lastSuccessAt,consecutiveFailures,createdById,abilities:{update,delete,run,pause}}`.

- `backupSchedules.list` (pagination; filters `collectionId?`) — admins: all; managers: schedules containing ≥1 collection they manage.
- `backupSchedules.info {id}`
- `backupSchedules.create` — `name, collectionIds[] (empty=whole workspace, admin only), destinationId, folderPrefix?, frequency, hour?, weekday?, retention, includeAttachments`. Non-admin must manage every collection (FR-016). Hourly rejected unless plan allows.
- `backupSchedules.update` — same fields optional; field-level rules per FR-015 (collections added/removed limited to managed ones; destination/folder change only if manager of all).
- `backupSchedules.pause` / `backupSchedules.resume` `{id}`
- `backupSchedules.run` `{id}` → `{data: run}`; if one is in flight → 200 `{data:{alreadyRunning:true}}`.
- `backupSchedules.delete {id}` — archives in the bucket remain.

## Runs / history

- `backupRuns.list` (pagination; filters `scheduleId?`, `type?`) — visible to those who may view the schedule (admins and managers of ≥1 covered collection); restores visible to starter and admins.
- Run item: `{id,type,scheduleId,scheduleName,trigger,state,skipReason,archiveKey,sizeBytes,verified,verificationLabel,error,startedById,startedAt,completedAt,durationMs,progress}`.

## Archives & restore

- `backups.archives` `{destinationId, cursor?}` → `{data:[{key,scheduleId,scheduleName,sizeBytes,createdAt,collectionIds}], pagination}` newest first. Non-admins limited per FR-028.
- `backups.restore`:
  ```json
  { "source": {"destinationId":"uuid","key":"prefix/folder/20261224T020000Z.zip"} | {"attachmentId":"uuid"},
    "mode": "in_place" | "new_collection",
    "collectionId": "uuid (in_place target / archive's original collection)",
    "archiveCollectionId?": "uuid (which collection in the archive)" }
  ```
  Auth: new collection → admin or `createCollection`; in place → admin or Manage on target. Key outside destination prefix → 400. Returns `{data: run}` (state `queued`).
- `backups.restoreStatus` is served by `backupRuns.info {id}` and websocket events.
- Upload of external zips: existing `attachments.create` with `preset: workspaceImport`, then `backups.restore` with `attachmentId`.

## Settings

`teams.update` accepts `preferences.backupsEnabled` and `preferences.collectionManagersCanBackup` (admin only).

## Realtime events (websocket)

`backups.completed {scheduleId, collectionIds, completedAt}` → collection channels (updates "Last backed up"); `backups.progress {runId, progress}` and `backups.finished {runId, state}` → the starter's user channel.

## Audit events (recorded, secrets excluded)

`backupDestinations.create|update|delete`, `backupSchedules.create|update|delete|run|pause|resume`, `backups.restore`, `backups.completed`, `backups.failed`.

## Collection presenter addition

`collections.info/list` include `lastBackedUpAt: string|null`, visible to anyone who can read the collection.

## Operator environment

| Variable | Default | Meaning |
|---|---|---|
| `BACKUPS_ENABLED` | `true` self-hosted / flag on cloud | disables plugin entirely |
| `BACKUP_MAX_ARCHIVE_SIZE` | 20 GB | per-run cap |
| `BACKUP_ALLOW_DEFAULT_CREDENTIALS` | `false` | permits empty keys (self-hosted only) |
