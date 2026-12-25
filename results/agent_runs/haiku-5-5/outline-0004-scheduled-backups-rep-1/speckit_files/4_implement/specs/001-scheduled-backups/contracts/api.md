# API Contract: Scheduled Backups

**Feature**: `001-scheduled-backups` | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

Outline's API uses RPC-style routes under `/api/`, each a `POST` to `/api/<resource>.<action>` with a JSON body and a JSON response of the form `{ data, policies? }`. Routes live in `server/routes/api/<resource>/<resource>.ts`, validate bodies with the validation middleware and schemas in `shared/schema/`, and format responses with presenters in `server/presenters/`. Errors use the existing `AuthorizationError`, `ValidationError`, and `NotFoundError` classes from `server/errors.ts`.

Every route requires authentication (`auth()` middleware). Routes that start network calls or runs use `rateLimiter`. No route returns a stored secret.

## Authorization summary

| Actor | Destinations and schedules | Runs and restores | Collection overview "Last backed up" |
|-------|----------------------------|-------------------|--------------------------------------|
| Admin | Full access | Full access | Yes |
| Collection manager (when `collectionManagersCanBackup` is on) | Create destinations; create schedules and edit those that include a collection they manage; add only collections they manage (FR-013) | Run and restore for schedules they can edit; restore into collections they manage | Yes |
| Collection manager (when off) | No access (FR-034) | No access | Yes |
| Member, viewer, guest | No access | No access | Only the `lastBackedUpAt` field on a collection in a schedule (FR-035) |

Policies live in `server/policies/backupSchedule.ts` and `server/policies/backupDestination.ts`, using cancan-style `allow` rules and the collection permission helpers in `server/policies/utils.ts`.

## Destinations

### `POST /api/backupDestinations.list`

- **Auth**: Admin or collection manager when allowed.
- **Body**: `{ limit?: number, offset?: number }`
- **Response**: `{ data: BackupDestination[], pagination }`

### `POST /api/backupDestinations.create`

- **Body**:
  ```text
  name: string (1-255)
  provider: "aws" | "r2" | "b2" | "minio" | "other"
  endpoint: string (absolute http or https URL)
  region: string (1-64)
  bucket: string (1-255)
  prefix?: string (1-1024, normalized)
  forcePathStyle: boolean
  accessKeyId?: string
  secretAccessKey?: string   (both or neither)
  ```
- **Response**: `{ data: BackupDestination }`. `secretHint` shows only the last four characters (FR-008).
- **Errors**: `400` invalid fields or half-filled credentials; `403` not allowed.

### `POST /api/backupDestinations.update`

- **Body**: `{ id: uuid, ...same fields as create, all optional }`
- **Rule**: an empty `secretAccessKey` keeps the saved secret (FR-006). Clearing credentials requires an explicit `clearCredentials: true`.
- **Response**: `{ data: BackupDestination }`

### `POST /api/backupDestinations.delete`

- **Body**: `{ id: uuid }`
- **Errors**: `400` with message naming the schedules that use the destination (FR-007).

### `POST /api/backupDestinations.check`

- **Body**: `{ id: uuid }`. The check can also run on unsaved fields through `backupDestinations.checkDraft` with the same body as `create`, which the form uses before saving (FR-003). When a draft has no access key, the check uses the server environment (FR-004).
- **Rate limit**: `rateLimiter` with a per-user limit (proposed: 10 per minute).
- **Response**:
  ```text
  {
    data: {
      ok: boolean,
      checkedAt: string (ISO 8601),
      steps: [
        { name: "write" | "list" | "read" | "delete", ok: boolean,
          status?: number, body?: string }   // body truncated to 2048 characters
      ]
    }
  }
  ```
- **Behaviour**: runs write, list, read, delete in order. A failing step stops the sequence and is returned with `status` and `body` (FR-003). The result is stored on the destination (`lastCheckedAt`, `lastCheckResult`).

## Schedules

### `POST /api/backupSchedules.list`

- **Body**: `{ limit?: number, offset?: number }`
- **Response**: `{ data: BackupSchedule[], pagination }`. Only schedules the actor can manage are returned (admin: all; manager: those with a managed collection).

### `POST /api/backupSchedules.info`

- **Body**: `{ id: uuid }`
- **Response**: `{ data: BackupSchedule }` with `lastRun` and `nextRunAt`.

### `POST /api/backupSchedules.create`

- **Body**:
  ```text
  name: string (1-255)
  destinationId: uuid
  folder?: string (single path segment)
  frequency: "hourly" | "daily" | "weekly"
  timeOfDay?: string ("HH:mm", required for daily and weekly)
  dayOfWeek?: integer 0-6 (required for weekly)
  retention: integer 1-365
  includeAttachments?: boolean (default true)
  collectionIds: uuid[]   (empty means all collections, admin only)
  ```
- **Rules**: hourly requires cloud-Enterprise or self-hosted (FR-037); manager may add only collections they manage (FR-013); destination must exist and belong to the workspace.
- **Response**: `{ data: BackupSchedule }`
- **Audit**: `backupSchedule.create` with changed field names, no secrets.

### `POST /api/backupSchedules.update`

- **Body**: `{ id: uuid, ...same fields as create, all optional }`
- **Rules**: same as create. Changing `frequency`, `timeOfDay`, `dayOfWeek` or `paused` recomputes `nextRunAt` and replaces the schedule's delayed job (research.md Decision 1).
- **Response**: `{ data: BackupSchedule }`

### `POST /api/backupSchedules.pause` and `POST /api/backupSchedules.resume`

- **Body**: `{ id: uuid }`
- **Response**: `{ data: BackupSchedule }`. Pausing does not stop a run in progress (spec assumption).

### `POST /api/backupSchedules.run`

- **Body**: `{ id: uuid }`
- **Rate limit**: `rateLimiter`.
- **Response**:
  - `200` `{ data: BackupRun }` with state `running`, when the run starts.
  - `409` with message "A backup is already running for this schedule", when the partial unique index rejects a second run (FR-014). The client shows this as the notice.

### `POST /api/backupSchedules.delete`

- **Body**: `{ id: uuid }`
- **Behaviour**: soft delete. A run in progress finishes; no further due runs start. Archives already in the destination are never deleted by this action.

## Runs

### `POST /api/backupRuns.list`

- **Body**: `{ scheduleId?: uuid, kind?: "backup" | "restore", limit?: number, offset?: number }`
- **Response**: `{ data: BackupRun[], pagination }`. Returns the last 90 days only (FR-016).

### `POST /api/backupRuns.info`

- **Body**: `{ id: uuid }`
- **Response**: `{ data: BackupRun }` with `progress` for restores (FR-032) and `summary` when finished.

## Archives and restore

### `POST /api/backups.archives`

- **Body**: `{ destinationId: uuid, folder?: string }`
- **Auth**: admin or collection manager (only for destinations they can use).
- **Response**: `{ data: Array<{ key: string, scheduleName?: string, size: number, lastModified: string }> }`, newest first (FR-025).

### `POST /api/backups.restore`

- **Body**:
  ```text
  source: { type: "destination", destinationId: uuid, key: string }
        | { type: "upload", attachmentId: uuid }   (zip uploaded through the existing import upload flow, as `imports.create` with `attachmentId`)
  mode: "new" | "inPlace"
  targetCollectionId?: uuid   (required for inPlace; defaults to the archive's collection when it still exists, FR-026)
  archivedCollectionId?: string   (required for inPlace when the archive holds several collections, FR-029)
  ```
- **Rules**:
  - Verification happens before any write (FR-023). A mismatch returns the run in state `failed` with reason `verification_failed` and message "This archive was changed after it was created" (FR-023).
  - `mode: "new"` requires permission to create collections.
  - `mode: "inPlace"` requires manage permission on the target collection. Pages outside the target are skipped (FR-027).
  - Archives larger than the configured limit are refused with a message naming the limit (FR-033).
- **Response**: `202 { data: BackupRun }` with `kind: "restore"` and state `running`. Progress comes from `backupRuns.info` (FR-032).
- **Audit**: `backup.restore` with actor, IP and mode.

**Upload source**: no new upload route is added. An uploaded zip is sent through the existing import upload flow (`attachments.create` with the `WorkspaceImport` preset), and the resulting attachment is referenced by `source.type = "upload"`. Research Decision 13 and the Settings → Import drop zone use the same flow.

## Team settings

### `POST /api/teams.update` (existing)

- **New field**: `preferences.collectionManagersCanBackup: boolean` (admin only, default `true`, FR-034).
- **Not writable**: `scheduledBackupsEnabled` (operator-managed, cloud per-workspace flag, FR-038).

### Instance-wide switch

- Env `SCHEDULED_BACKUPS_ENABLED`. When `false`, all backup routes return `403` with a message that the feature is turned off for this instance, and due runs are not started.

## Collection presenter (existing `collections.info` and `collections.list`)

- **New field**: `lastBackedUpAt: string | null`. Set only when the collection is in at least one schedule and has a successful run (FR-035). Returned to every user who can read the collection; contains no other backup information.

## Presenters

- `presentBackupDestination`: id, name, provider, endpoint, region, bucket, prefix, forcePathStyle, hasCredentials, secretHint, lastCheckedAt, lastCheckResult, createdAt, updatedAt. Never includes `accessKeyId` or `secretAccessKey` in full.
- `presentBackupSchedule`: id, name, destinationId, folder, frequency, timeOfDay, dayOfWeek, retention, includeAttachments, allCollections, collectionIds, paused, nextRunAt, lastRunAt, consecutiveFailures, createdAt, updatedAt.
- `presentBackupRun`: id, kind, scheduleId, destinationId, state, reason, error, trigger, startedAt, finishedAt, archiveKey, archiveSize, verification, progress, summary.

## Events and notifications

| Event | Triggered by | Recipients |
|-------|--------------|------------|
| `backupSchedule.create`, `.update`, `.delete`, `.pause`, `.resume`, `.run` | API actions | Audit log only (FR-036) |
| `backup.complete`, `backup.failed` | Runner | Audit log only |
| `backup.restore` | Restore start and finish | Audit log only |
| `NotificationEventType.BackupScheduleFailed` | Third consecutive failure | Schedule creator and all workspace admins, in-app and email (FR-017) |
