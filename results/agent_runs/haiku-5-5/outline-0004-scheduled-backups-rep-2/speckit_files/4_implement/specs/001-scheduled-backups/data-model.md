# Data Model: Scheduled Backups

**Feature**: `001-scheduled-backups` | **Inputs**: [spec.md](./spec.md) Key Entities and FR-001 to FR-041, [research.md](./research.md) R-002 to R-012

Table and column names are the snake_case database names. Sequelize model attributes are camelCase, as elsewhere in `server/models/`. Every table has `id` (UUID, primary key), `created_at` and `updated_at`, following the repository's model base.

## Existing entities used

| Entity | Used for | Change |
|---|---|---|
| `teams` (`Team`) | Workspace; owns destinations, schedules, runs | Add `timezone` (IANA name, not null, default `UTC`) (R-004) |
| `collections` (`Collection`) | Collections in schedules; personal collections where `owner_id` is not null | None |
| `documents` (`Document`) | Restored documents, including trashed and soft-deleted rows | None |
| `attachments` (`Attachment`) | Restored attachments, reused when the id still exists | None |
| `imports` (`Import`), `import_tasks` | As-new restore reuses the existing JSON import | None |
| `notifications` (`Notification`) | Failure notices for admins and creator | Add `backupsFailing` to `NotificationEventType` (no schema change) |
| `events` (`Event`) | Audit trail (FR-041) | New event names in the `server/types.ts` union (no schema change) |

## New entities

### BackupDestination (`backup_destinations`)

A workspace-owned connection to one S3-compatible bucket (spec: Backup Destination).

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | Primary key |
| `team_id` | UUID | no | FK `teams.id`, `ON DELETE CASCADE` |
| `name` | string(255) | no | Unique per team among non-deleted rows |
| `provider` | string | no | `amazon_s3`, `cloudflare_r2`, `backblaze_b2`, `wasabi`, `google_cloud_storage`, `minio`, `other_s3` |
| `endpoint` | string(2048) | no | `http:` or `https:` URL; link-local addresses refused (R-006) |
| `region` | string(64) | no | |
| `bucket` | string(255) | no | |
| `prefix` | string(1024) | yes | Path prefix within the bucket; normalized, no leading `/` |
| `path_style` | boolean | no | Default from provider preset; editable (FR-002) |
| `credentials_encrypted` | text | yes | AES-256-GCM ciphertext of `{ accessKeyId, secretAccessKey }`; null when the SDK default chain is used (R-002) |
| `last_check_result` | JSONB | yes | `{ checkedAt, ok, steps: [{ name, ok, httpStatus?, message? }] }`, never contains credentials |
| `created_by_id` | UUID | yes | FK `users.id`, `ON DELETE SET NULL` |
| `deleted_at` | timestamp | yes | Soft delete (paranoid) |

**Constraints and indexes**

- `UNIQUE (team_id, name) WHERE deleted_at IS NULL` (partial).
- `INDEX (team_id)`.
- Deletion is refused in the command while any non-deleted schedule references the destination (FR-007). The message lists those schedules.

**Validation**

- `name`: 1 to 255 characters after trim.
- `endpoint`: parseable URL, protocol `http:` or `https:`, no link-local host (R-006).
- `bucket`: 3 to 63 characters, S3 naming rules for bucket names (for `minio`, `other_s3`, relaxed to 1 to 255).
- `prefix`: no `..` segments, no leading `/`, max 1024 characters.

### BackupSchedule (`backup_schedules`)

A named, workspace-owned plan (spec: Backup Schedule). Paranoid (soft-deleted) so run history survives deletion until retention removes it.

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | Primary key. Also the archive folder name (R-010, Other decisions) |
| `team_id` | UUID | no | FK `teams.id`, `ON DELETE CASCADE` |
| `destination_id` | UUID | no | FK `backup_destinations.id`, `ON DELETE RESTRICT` |
| `name` | string(255) | no | Unique per team among non-deleted rows |
| `prefix` | string(1024) | yes | Extra folder prefix below the destination prefix (FR-009) |
| `frequency` | string | no | `hourly`, `daily`, `weekly` |
| `time_of_day` | string(5) | yes | `HH:mm` in the team time zone; required for daily and weekly, null for hourly |
| `weekday` | smallint | yes | 0 (Sunday) to 6; required for weekly only |
| `retention` | smallint | no | 1 to 365 (FR-009) |
| `include_attachments` | boolean | no | Default `true` (FR-009) |
| `include_all_collections` | boolean | no | True when the schedule covers the whole workspace (FR-010); admin-only |
| `paused` | boolean | no | Default `false` |
| `next_run_at` | timestamp | yes | Next occurrence, UTC. Null when paused or when the schedule has no future occurrence (not expected) |
| `last_run_at` | timestamp | yes | Start of the most recent backup run |
| `last_success_at` | timestamp | yes | Finish of the most recent `complete` backup run |
| `failure_streak` | integer | no | Consecutive failed backup runs; reset on success (FR-019). Default 0 |
| `created_by_id` | UUID | yes | FK `users.id`, `ON DELETE SET NULL`. The schedule continues to run when this user leaves (FR-011) |
| `deleted_at` | timestamp | yes | Soft delete (paranoid) |

**Constraints and indexes**

- `UNIQUE (team_id, name) WHERE deleted_at IS NULL` (FR-009, spec assumption).
- `UNIQUE (destination_id, prefix) WHERE deleted_at IS NULL` (prefix collisions refused on save, spec edge case). `prefix` is coalesced to `''` in the index expression.
- `INDEX (next_run_at) WHERE paused = false AND deleted_at IS NULL` (scheduler tick, R-003).
- `CHECK (frequency <> 'weekly' OR weekday IS NOT NULL)` and `CHECK (frequency = 'hourly' OR time_of_day IS NOT NULL)`.
- `CHECK (retention BETWEEN 1 AND 365)`.

**Validation (commands and zod schemas)**

- At least one collection, unless `include_all_collections` is true, and then only for admins (FR-010, FR-014).
- Every collection must be readable by the editor (FR-013).
- A collection manager can save only if they manage every included collection (FR-014); edits limited to collections they can see (FR-013).
- `hourly` is refused unless the team's plan includes `HourlyBackups` on cloud (R-005).

### BackupScheduleCollection (`backup_schedule_collections`)

Join table linking a schedule to the collections it covers.

| Column | Type | Null | Notes |
|---|---|---|---|
| `schedule_id` | UUID | no | FK `backup_schedules.id`, `ON DELETE CASCADE` |
| `collection_id` | UUID | no | FK `collections.id`, `ON DELETE CASCADE` |

**Constraints**: primary key `(schedule_id, collection_id)`; `INDEX (collection_id)` for the collection-deleted processor.

### BackupRun (`backup_runs`)

One execution of a backup occurrence (scheduled, manual or skipped) or one restore (spec: Backup Run). Kept 90 days (FR-018).

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | Primary key |
| `team_id` | UUID | no | FK `teams.id`, `ON DELETE CASCADE` |
| `type` | string | no | `backup` or `restore` |
| `schedule_id` | UUID | yes | FK `backup_schedules.id`, `ON DELETE SET NULL`. Null for restores |
| `destination_id` | UUID | yes | FK `backup_destinations.id`, `ON DELETE SET NULL`. Source of a backup or restore archive |
| `triggered_by_id` | UUID | yes | FK `users.id`, `ON DELETE SET NULL`. Null for scheduled runs (spec: Backup Run) |
| `trigger` | string | no | `scheduled`, `manual`, `restore` |
| `occurrence_at` | timestamp | yes | Scheduled time this run covers (UTC). Null for manual and restore runs. Used for idempotent claims |
| `state` | string | no | `queued`, `running`, `complete`, `failed`, `skipped`, `waiting` (restore only) |
| `skip_reason` | string | yes | `paused` when `state = skipped` |
| `restore_mode` | string | yes | `as_new_collection`, `in_place` (restores only) |
| `target_collection_id` | UUID | yes | FK `collections.id`, `ON DELETE SET NULL` (restores only) |
| `collection_ids` | JSONB | no | Snapshot of covered collection ids at run start (drives "Last backed up", R-012); `[]` for restores |
| `archive_key` | string(2048) | yes | Object key in the destination (backups) or source (restores) |
| `archive_size` | bigint | yes | Bytes |
| `integrity` | string | no | `verified`, `not_verified`, `not_applicable` (spec: Backup Run). Backups are `not_applicable`; restores are `verified` or `not_verified` (unlabelled archives) |
| `error` | text | yes | Provider or validation error shown to users; never includes secrets |
| `retention_error` | text | yes | Set when retention failed after a successful upload (spec edge case) |
| `removed_collection_count` | integer | no | Collections dropped from the schedule at run start (spec edge case). Default 0 |
| `progress` | JSONB | no | Restores: `{ documentsRestored, attachmentsRestored, skippedDocumentIds, unresolvedReferences }`; backups: `{}`. Default `{}` |
| `started_at` | timestamp | yes | |
| `finished_at` | timestamp | yes | |
| `heartbeat_at` | timestamp | yes | Refreshed each minute while running; stale runs fail (R-003) |

**Constraints and indexes**

- Partial unique `(schedule_id) WHERE type = 'backup' AND state IN ('queued', 'running')`: at most one active backup per schedule (FR-015, R-003).
- Partial unique `(schedule_id, occurrence_at) WHERE occurrence_at IS NOT NULL`: idempotent claims for occurrences.
- `INDEX (schedule_id, created_at DESC)`: run history per schedule.
- `INDEX (team_id, created_at DESC)`: run history and restore lists per workspace.
- GIN index on `collection_ids` (`jsonb_path_ops`): "Last backed up" lookups (R-012).
- `INDEX (created_at)`: 90-day cleanup (R-010, Other decisions).
- `CHECK (type = 'backup' OR schedule_id IS NULL)`, `CHECK (type = 'restore' OR restore_mode IS NULL)`.

### BackupScheduleCollection and run snapshot

`collection_ids` on the run is a snapshot, not a foreign key, so runs remain meaningful after collections are deleted.

## Archive (not a table)

A zip object in the destination, identified by its key (FR-022):

```text
<destination.prefix>/<schedule.prefix>/<schedule.id>/<YYYY-MM-DDTHH-mm-ssZ>.zip
```

- Timestamp is the UTC run time (`occurrence_at` for scheduled runs, `started_at` for manual runs).
- Folder is the schedule's UUID, so the location can be recovered without a database lookup (FR-022) and renames never change it.
- Contents and manifest: `contracts/archive-manifest.schema.json`.
- Retention considers only keys under `<schedule folder>/` and only files matching the timestamp pattern.

## Derived values (not stored)

| Value | Derivation |
|---|---|
| `accessKeyIdSuffix` | Last four characters of the decrypted access key id, or null (FR-008) |
| `hasSecret` | `credentials_encrypted IS NOT NULL` and the stored credentials include a secret (FR-008) |
| `lastBackedUpAt` (per collection) | `MAX(finished_at)` over `complete` backup runs whose `collection_ids` contains the collection (R-012) |
| `nextRunAt` (preview) | `shared/utils/backupSchedule.ts` `nextOccurrence(...)` (R-004) |
| `hasActiveRun` | Existence of a `queued` or `running` backup for the schedule |

## State transitions

### BackupRun (backup)

```text
            claim (tick or Run now)
   ┌───────────────────────────────┐
   │                               ▼
(new) ──► queued ──► running ──► complete
   │         │          │
   │         │          └──────► failed   (provider error, cap exceeded, no collections,
   │         │                              or stopped with stale heartbeat)
   │         └──────────────────► failed   (enqueue failed after retries)
   └──► skipped                             (paused at occurrence; terminal, never queued)
```

- `complete` with `retention_error` set is still `complete` (spec edge case).
- `failed` increments `schedules.failure_streak`; `complete` resets it to 0 (FR-019).

### BackupRun (restore)

```text
(new) ──► queued ──► running ──► complete
              │          │
              │          └──────► failed     (verification failed, unrecognized export,
              │                               duplicate ids, provider error)
              └──► waiting ──► queued        (collection locked by another restore; re-enqueued after 60 s)
```

- `failed` before any write leaves the target collection unchanged (spec: integrity failures write nothing).
- `complete` records `progress` totals and the summary (spec FR-033).

### BackupSchedule

```text
active ──pause──► paused ──resume──► active
   │                 │
   └──delete──► deleted (soft)   ◄──delete── paused
```

- While `paused`, the tick records `skipped` runs for each missed occurrence and does not start backups (FR-016).
- "Run now" on a paused schedule runs once and does not change `paused` (spec edge case).

### BackupDestination

```text
exists ──(referenced by any non-deleted schedule)──► delete refused (FR-007)
exists ──(not referenced)──► soft deleted
```

## Relationships

```text
Team 1 ──< BackupDestination 1 ──< BackupSchedule >──< Collection   (via backup_schedule_collections)
                                   │
                                   └──< BackupRun (backup, schedule_id)
Team 1 ──< BackupRun (restore, destination_id, target_collection_id)
BackupRun.triggered_by_id → User (nullable)
BackupSchedule.created_by_id → User (nullable)
```

## Migrations

Created with `yarn sequelize migration:create --name=<name>` and applied with `yarn db:migrate` (AGENTS.md). Each migration is reversible.

1. `create-backup-destinations`: table, partial unique name index, `team_id` index.
2. `create-backup-schedules`: table, partial unique indexes, due-time partial index, checks.
3. `create-backup-schedule-collections`: join table, primary key, `collection_id` index.
4. `create-backup-runs`: table, partial unique active-run index, occurrence index, history indexes, GIN index on `collection_ids`, checks.
5. `add-team-timezone`: `teams.timezone` default `UTC`.

Indexes are created on new empty tables, so none needs `CREATE INDEX CONCURRENTLY`. The `teams` column add is a metadata-only change with a constant default in PostgreSQL 11+.

## Presentation (API output)

- `BackupDestination` presenter: id, name, provider, endpoint, region, bucket, prefix, pathStyle, accessKeyIdSuffix, hasSecret, lastCheck, warnings (plain `http`), createdAt, updatedAt. Never: `credentials_encrypted`, decrypted values.
- `BackupSchedule` presenter: all non-secret fields, collectionIds, destinationId, nextRunAt, lastRunAt, lastSuccessAt, failureStreak, hasActiveRun, nextRunPreview (client-computed or server-computed).
- `BackupRun` presenter: id, type, trigger, state, skipReason, scheduleId, startedAt, finishedAt, archiveKey, archiveSize, integrity, error, retentionError, progress. Never includes credentials or the endpoint's credentials.
