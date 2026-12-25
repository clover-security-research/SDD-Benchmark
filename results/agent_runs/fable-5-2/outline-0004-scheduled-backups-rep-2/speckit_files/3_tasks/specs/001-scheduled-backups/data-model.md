# Data Model: Scheduled Backups

**Feature**: `001-scheduled-backups` | **Date**: 2026-12-25 | **Research**: [research.md](./research.md)

All tables use UUID primary keys, `createdAt`/`updatedAt`, and are created with Sequelize CLI migrations in `server/migrations/`. Indexes on existing tables are created concurrently. Every row carries `teamId`, and every query filters by it.

## Entity overview

```text
Team 1──* BackupDestination 1──* BackupSchedule *──* Collection   (through BackupScheduleCollection)
                    │                    │
                    └────────* BackupRun *┘        BackupRun ──0..1 Import (restore as new)
                                   │                BackupRun ──0..1 Collection (restore target)
                                   └──0..1 User (startedBy)
```

## BackupDestination — `backup_destinations`

Model: `server/models/BackupDestination.ts` (`ParanoidModel`, `eventNamespace = "backupDestinations"`).

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | UUID | no | |
| `teamId` | UUID → `teams` (cascade) | no | Owner of the destination (FR-009). |
| `createdById` | UUID → `users` (set null) | yes | Remembered for FR-012; not ownership. |
| `name` | STRING(100) | no | Trimmed, 1 – 100 characters. |
| `provider` | STRING | no | One of `BackupProvider`: `s3`, `r2`, `b2`, `wasabi`, `gcs`, `minio`, `other`. Only used for pre-fill and metrics. |
| `endpoint` | STRING(2048) | no | `http:` or `https:` URL, no credentials, no query. Checked by `BackupEndpointValidator`. |
| `region` | STRING(64) | no | |
| `bucket` | STRING(255) | no | |
| `prefix` | STRING(512) | no | Default `""`. Key validation rules (research D11). |
| `forcePathStyle` | BOOLEAN | no | |
| `accessKeyId` | STRING(255) | yes | Null together with the secret when server credentials are used. |
| `secretAccessKey` | BLOB, `@Encrypted` | yes | Excluded from the default scope; loaded with the `withSecret` scope by `BackupStorageClient` only. |
| `secretUpdatedAt` | DATE | yes | Set whenever a non-empty secret is written. |
| `usesServerCredentials` | BOOLEAN | no | Default `false`. True only when both keys are null. |
| `lastCheckedAt` | DATE | yes | `@SkipChangeset`. |
| `lastCheck` | JSONB | yes | `@SkipChangeset`. `{ write, list, read, delete }`, each `{ ok: boolean, status?: number, code?: string }`. No message text. |
| `deletedAt` | DATE | yes | |

Indexes: `(teamId)`.

Validation rules:

- Either both key fields are present or both are absent (FR-007).
- Keys absent requires `env.BACKUPS_ALLOW_SERVER_CREDENTIALS`, a self-hosted instance and an admin actor.
- Endpoint passes the outbound rule (FR-003) and is not Outline's own storage location (FR-008).
- On update, an empty or missing `secretAccessKey` keeps the stored value (FR-011).
- Cannot be deleted while a non-deleted schedule references it (FR-013); enforced in the route inside the transaction under a row lock on the destination, and by the foreign key (`RESTRICT`).
- Changing `endpoint`, `bucket` or `prefix` re-runs the folder clash check for its schedules (research D11).

## BackupSchedule — `backup_schedules`

Model: `server/models/BackupSchedule.ts` (`ParanoidModel`, `eventNamespace = "backupSchedules"`).

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | UUID | no | |
| `teamId` | UUID → `teams` (cascade) | no | Owner of the schedule (FR-017). |
| `createdById` | UUID → `users` (set null) | yes | Used only for failure notices. Runs never act as this user. |
| `destinationId` | UUID → `backup_destinations` (restrict) | no | Must be in the same team. |
| `name` | STRING(100) | no | |
| `scope` | ENUM `collections` \| `workspace` | no | Explicit (FR-016). |
| `prefix` | STRING(512) | yes | The optional extra prefix as entered. |
| `folder` | STRING(512) | no | Effective folder relative to the destination prefix: `prefix` or a slug of `name`, with a suffix when needed. |
| `frequency` | ENUM `hourly` \| `daily` \| `weekly` | no | |
| `hour` | SMALLINT | yes | 0 – 23. Required for `daily` and `weekly`; null for `hourly`. |
| `weekday` | SMALLINT | yes | 0 (Sunday) – 6. Required for `weekly`; null otherwise. |
| `retentionCount` | SMALLINT | no | 1 – 365. |
| `includeAttachments` | BOOLEAN | no | Default `true`. |
| `pausedAt` | DATE | yes | Null = active. |
| `nextRunAt` | DATE | yes | `@SkipChangeset`. Next due instant in UTC. |
| `lastRunAt` | DATE | yes | `@SkipChangeset`. Start of the last run of any outcome. |
| `lastSuccessAt` | DATE | yes | `@SkipChangeset`. |
| `consecutiveFailures` | INTEGER | no | `@SkipChangeset`. Default 0. |
| `deletedAt` | DATE | yes | |

Indexes: `(teamId)`; `(destinationId)`; unique `(destinationId, folder) WHERE "deletedAt" IS NULL`; `(nextRunAt) WHERE "pausedAt" IS NULL AND "deletedAt" IS NULL`.

Validation rules:

- `scope = workspace` ⇒ no rows in the join table, admin actor only.
- `scope = collections` ⇒ at least one row in the join table at all times (FR-021); a request that would leave none is refused, it never becomes a workspace schedule.
- `frequency = hourly` on cloud requires `PlanFeature.HourlyBackups` (FR-029).
- `folder` passes key validation and the clash check (research D11).

State transitions:

```text
active ──pause──▶ paused ──resume──▶ active
   │                 │
   └────delete───────┴──▶ deleted (soft)
```

`nextRunAt` is recomputed on create, resume, change of frequency/hour/weekday, change of the workspace time zone, and at the end of each run or skip.

## BackupScheduleCollection — `backup_schedule_collections`

Model: `server/models/BackupScheduleCollection.ts`.

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | UUID | no | |
| `scheduleId` | UUID → `backup_schedules` (cascade) | no | |
| `collectionId` | UUID → `collections` (cascade) | no | Must be in the schedule's team and not personal. |
| `createdAt` | DATE | no | |

Indexes: unique `(scheduleId, collectionId)`; `(collectionId)`.

Collections are soft-deleted, so a row survives the deletion of its collection. A run ignores collections with `deletedAt` set; when none are left the run is recorded as `skipped` with reason `no_collections` (edge case "all collections of a schedule are gone").

## BackupRun — `backup_runs`

Model: `server/models/BackupRun.ts` (`IdModel`, `eventNamespace = "backupRuns"`).

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | UUID | no | |
| `teamId` | UUID → `teams` (cascade) | no | |
| `type` | ENUM `backup` \| `restore` | no | |
| `scheduleId` | UUID → `backup_schedules` (set null) | yes | Backups. |
| `scheduleName` | STRING(100) | yes | Copied at run time so that archive lists keep a name after the schedule is deleted. |
| `destinationId` | UUID → `backup_destinations` (set null) | yes | Where the archive is, or was read from. |
| `startedById` | UUID → `users` (set null) | yes | Null for runs started by the scheduler. Set for Run now and for restores. |
| `trigger` | ENUM `schedule` \| `manual` | yes | Backups. |
| `state` | ENUM `queued` \| `running` \| `complete` \| `failed` \| `skipped` | no | |
| `error` | STRING(255) | yes | Short classified reason (research D18). |
| `skipReason` | ENUM `paused` \| `no_collections` \| `disabled` | yes | |
| `archiveKey` | STRING(1024) | yes | Full object key at the destination. |
| `archiveSize` | BIGINT | yes | Bytes. |
| `archiveDeletedAt` | DATE | yes | Set by retention. |
| `collectionIds` | JSONB (array of UUID) | no | Default `[]`. Backups: collections written. Restores: collections restored. Replaced, never mutated in place. |
| `warnings` | JSONB | yes | For example attachments missing from storage, retention deletions that failed. Counts and codes only. |
| `mode` | ENUM `new_collection` \| `in_place` | yes | Restores. |
| `source` | ENUM `destination` \| `upload` | yes | Restores. |
| `attachmentId` | UUID → `attachments` (set null) | yes | Uploaded archive, or the staged copy for restore as new. |
| `targetCollectionId` | UUID → `collections` (set null) | yes | Restore in place: the target. Restore as new: the created collection, once known. |
| `sourceCollectionId` | UUID | yes | Restore in place: id of the collection inside the archive. Not a foreign key. |
| `importId` | UUID → `imports` (set null) | yes | Restore as new. |
| `verification` | ENUM `verified` \| `unsigned` \| `failed` | yes | Restores. `unsigned` is shown as "Created outside Scheduled Backups". |
| `progress` | JSONB | yes | `{ documentsTotal, documentsDone, attachmentsTotal, attachmentsDone }`. |
| `summary` | JSONB | yes | `{ restored, created, broughtBack, skipped, unchanged, attachmentsReused, attachmentsUploaded, attachmentsMissing, urlIdsChanged, stoppedEarly }` — counts only. |
| `ip` | STRING | yes | Address of the person who started a manual run or restore; reused for the events the task writes. |
| `startedAt` | DATE | yes | |
| `finishedAt` | DATE | yes | |

Indexes:

- `(scheduleId, createdAt)` for history.
- `(teamId, type, createdAt)`.
- `(destinationId, archiveKey)` for archive listing and the FR-034 record check.
- GIN on `collectionIds` (`jsonb_path_ops`) for "runs containing this collection".
- unique `(scheduleId) WHERE type = 'backup' AND state IN ('queued','running')` (FR-023).
- unique `(targetCollectionId) WHERE type = 'restore' AND mode = 'in_place' AND state IN ('queued','running')` (FR-045).

State transitions:

```text
(scheduler / Run now / restore request)
        │
        ▼
     queued ──▶ running ──▶ complete
        │          └──────▶ failed
        └──▶ skipped          ▲
                              └── ErrorTimedOutBackupRunsTask (active too long)
```

`complete`, `failed` and `skipped` are terminal. A late callback never changes a terminal state: the task reloads the row under a `NO_KEY_UPDATE` lock before writing a terminal state and leaves it alone if it is already terminal.

Retention of rows: see research D15.

## Changes to existing tables

| Table | Change | Purpose |
|-------|--------|---------|
| `attachments` | add `preset` STRING, nullable | Marks archives uploaded for restore (FR-039). Existing rows stay null. |
| `notifications` | add `backupScheduleId` UUID → `backup_schedules` (cascade), nullable, with a partial index where not null | Target of the failure notice (FR-028). |
| `imports` | no schema change. `scratch` JSON gains optional `collectionIds: string[]` for the JSON service | Allow-list for restore as new (research D22). Readers treat a missing value as "all". |

## Shared types and constants

`shared/types/backups.ts` (re-exported from `shared/types/index.ts`):

- `BackupProvider`, `BackupScope`, `BackupFrequency`, `BackupRunType`, `BackupRunState`, `BackupRunTrigger`, `BackupSkipReason`, `BackupRestoreMode`, `BackupRestoreSource`, `BackupVerification`.
- `BackupCheckStep` and `BackupCheckResult`.

`shared/types/team.ts`: `TeamPreference.ScheduledBackups`, `TeamPreference.MembersCanManageBackups`, `TeamPreference.BackupTimezone`, with defaults `false`, `true`, `"UTC"` in `shared/constants.ts` and validation in `server/routes/api/teams/schema.ts`.

`shared/types/plans.ts`: `PlanFeature.ScheduledBackups`, `PlanFeature.HourlyBackups`; `shared/utils/PlanHelper.ts` updated so Business does not include `HourlyBackups`.

`shared/types/notifications.ts`: `NotificationEventType.BackupFailed = "backups.failed"`, default `true`.

`shared/types/attachments.ts`: `AttachmentPreset.BackupRestore = "backupRestore"`.

`shared/validations.ts`: `BackupValidation` (`maxNameLength: 100`, `maxPrefixLength: 512`, `minRetention: 1`, `maxRetention: 365`, `maxCheckMessageLength: 4000`, `archiveNamePattern`).

`shared/utils/backups.ts`: provider presets (endpoint template, default path style) and `isValidBackupKeyPrefix`.

## Environment variables (`server/env.ts`)

| Variable | Default | Meaning |
|----------|---------|---------|
| `BACKUPS_ENABLED` | `true` | Instance-wide switch (FR-053). When false, no ability is granted, no run or restore starts, data is kept. |
| `BACKUPS_MAX_ARCHIVE_SIZE` | `21474836480` (20 GB) | Largest archive a backup may write (FR-026). |
| `BACKUPS_ALLOW_SERVER_CREDENTIALS` | `false` | Allows destinations without keys on self-hosted instances (FR-007). Ignored when cloud hosted. |
| `BACKUPS_RUN_TIMEOUT` | `43200000` (12 h) | Age after which an active run is failed by the reaper. |

`BACKUPS_ENABLED` and `BACKUPS_ALLOW_SERVER_CREDENTIALS` are exposed to the client through `server/presenters/env.ts` so the UI can hide what is unavailable.

## Mapping of spec entities

| Spec entity | Implementation |
|-------------|----------------|
| Backup destination | `BackupDestination` |
| Backup schedule | `BackupSchedule` + `BackupScheduleCollection` |
| Backup run | `BackupRun` (both types) |
| Archive | Object at the destination or an `Attachment` with `preset = backupRestore`; format in [contracts/archive-format.md](./contracts/archive-format.md) |
| Workspace backup settings | Team preferences `ScheduledBackups`, `MembersCanManageBackups`, `BackupTimezone` |
