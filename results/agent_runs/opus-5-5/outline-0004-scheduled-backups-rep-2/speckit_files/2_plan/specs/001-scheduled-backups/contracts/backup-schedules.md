# Contract: Backup Schedules API

The RPC routes live in `plugins/backups/server/api/backupSchedules.ts` and the presenter in `server/presenters/backupSchedule.ts`. The common rules are the same as in [backup-destinations.md](./backup-destinations.md).

## Presented object: `BackupSchedule`

```json
{
  "id": "uuid",
  "name": "Nightly — departments",
  "slug": "nightly-departments-a1b2c3",
  "backupDestinationId": "uuid",
  "prefix": "",
  "folder": "outline/nightly-departments-a1b2c3",
  "collectionIds": ["uuid", "uuid"],
  "frequency": "daily",
  "timeOfDay": "02:00",
  "weekday": null,
  "timezone": "Europe/Oslo",
  "retention": 30,
  "includeAttachments": true,
  "pausedAt": null,
  "nextRunAt": "…",
  "lastRunAt": "…",
  "lastSuccessAt": "…",
  "consecutiveFailures": 0,
  "reviewRequiredAt": null,
  "reviewReason": null,
  "createdBy": { /* presentUser, or null */ },
  "createdAt": "…",
  "updatedAt": "…"
}
```

The `policies` entries for each schedule expose these abilities:

- `read` and `maintain`: change timing, retention and attachments, pause, run now, and add or remove collections the user manages.
- `manageAll`: change the destination or prefix, remove any collection, and delete.

The client shows or hides controls using these abilities.

## Endpoints

### `backupSchedules.list`

- **Body**: pagination, plus optional `backupDestinationId` and optional `collectionId`.
- **Response**: admins see every schedule. Other users see only schedules where they manage at least one of the `collectionIds`. A whole-workspace schedule is visible to admins only.
- **Flags**: `reviewRequiredAt` appears in admin results so the UI can show "Needs review" (US5.6).

### `backupSchedules.info`

- **Body**: `{ id }`.
- **Authorization**: `read`.

### `backupSchedules.create`

- **Body**:

  ```json
  { "name": "string 1–255", "backupDestinationId": "uuid", "prefix": "string?",
    "collectionIds": ["uuid"], "frequency": "hourly|daily|weekly",
    "timeOfDay": "HH:mm?", "weekday": "0–6?", "timezone": "IANA? (default user tz or UTC)",
    "retention": "1–365", "includeAttachments": "boolean (default true)" }
  ```

- **Authorization**: `createBackupSchedule` on the team, plus `read` on the destination.
- **Validation and errors**:
  - `400` "Only admins can back up the whole workspace." when a non-admin sends an empty `collectionIds` (FR-012).
  - `403` "You can only add collections you manage." when a non-admin includes a collection they cannot `update` (FR-013).
  - `400` "Hourly backups are not available on your plan." (FR-025)
  - `400` "This folder overlaps with the schedule “X” on the same destination." (FR-016)
- **Effects**: computes `nextRunAt` and records the audit event `backupSchedules.create`.

### `backupSchedules.update`

- **Body**: `{ id, ...any create field, pausedAt? }`. Use `pause` and `resume` for the paused state.
- **Authorization**: `maintain` on the schedule. In addition, the `backupScheduleUpdater` command diffs the request:

  | Change | Requires |
  |---|---|
  | name, frequency, timeOfDay, weekday, timezone, retention, includeAttachments | `maintain` |
  | add collection X | admin, or `can(user, "update", X)` |
  | remove collection X | admin, or `can(user,"update",X)`, or `manageAll` |
  | collectionIds becomes empty | admin |
  | backupDestinationId, prefix | `manageAll` |

  A failed rule returns `403` naming the field.
- **Validation**: the folder-isolation check is run again.
- **Audit event**: `backupSchedules.update`, with field names in `changes`.

### `backupSchedules.delete`

- **Body**: `{ id }`.
- **Authorization**: `manageAll`.
- **Behavior**: soft delete. Archives already in the destination are kept.

### `backupSchedules.pause` and `backupSchedules.resume`

- **Body**: `{ id }`.
- **Authorization**: `maintain`.
- **Audit events**: `backupSchedules.pause` and `backupSchedules.resume`.

### `backupSchedules.run` (Run now)

- **Rate limit**: `FivePerMinute`.
- **Body**: `{ id }`.
- **Authorization**: `maintain`.
- **Behavior**: inserts a `BackupRun` with `trigger: manual`, state `pending` and `createdById` set to the actor, then enqueues `BackupRunTask` after commit.
- **Responses**:
  - `200` `{ data: BackupRun }`.
  - `409` `{ error: "backup_in_progress", message: "A backup is already running for this schedule." }` when the partial unique index rejects the run (FR-017).
- **Audit event**: `backupSchedules.run`.

### `backupSchedules.acknowledgeReview`

- **Body**: `{ id }`.
- **Authorization**: `manageAll`.
- **Behavior**: clears `reviewRequiredAt` and `reviewReason` (FR-018).

### `backupRuns.list`

- **Body**: `{ backupScheduleId?, type?, ...pagination }`.
- **Authorization**:
  - With a schedule: `read` on that schedule.
  - With `type=restore` and no schedule: admins see every run, and other users see their own restores.
- **Response**: `BackupRun[]`, newest first.

`BackupRun` presented fields: `id`, `type`, `trigger`, `state`, `skipReason`, `backupScheduleId`, `backupDestinationId`, `archiveKey`, `size`, `error`, `verification`, `mode`, `targetCollectionId`, `includedCollectionIds`, `skippedCollectionIds`, `progress`, `summary`, `startedAt`, `finishedAt`, `durationMs`, `createdBy`.

### `backups.collectionStatus`

- **Body**: `{ collectionId }`.
- **Authorization**: `read` on the collection. This is open to every reader, including viewers and guests (US7).
- **Response**: `{ data: { collectionId, lastBackedUpAt: ISO | null } }`. The value is `null` when the collection is not in an active schedule (R22).
