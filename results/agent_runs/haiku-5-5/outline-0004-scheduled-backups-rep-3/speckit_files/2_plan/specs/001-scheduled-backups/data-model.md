# Data Model: Scheduled Backups

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md) | **Date**: 2026-12-24

Entities follow the spec's Key Entities. Table and column names follow the repository's snake_case table names and camelCase model attributes (see `server/models/FileOperation.ts`, `server/models/Import.ts`). Sequelize models live in `server/models/`. Migrations are generated with `yarn sequelize migration:create --name=add-scheduled-backups`.

## Entity overview

```text
Team 1 ──── * BackupDestination 1 ──── * BackupSchedule 1 ──── * BackupRun
                                             │
                                             └── collectionIds ──► Collection (by id, may be empty)
BackupRun (type restore) ──► Collection (targetCollectionId)
Collection.lastBackedUpAt ◄── written after a Complete scheduled run
```

Archives are not a table. They are objects in a destination, located by path, and their manifest is read from the archive itself (see [contracts/archive-format.md](./contracts/archive-format.md)).

## BackupDestination

Table `backup_destinations`. Belongs to a team (workspace).

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| id | UUID | PK | |
| teamId | UUID | FK teams, not null, indexed | Workspace ownership (FR-005) |
| createdById | UUID | FK users, not null | Edit and delete are limited to admins and this user (FR-034) |
| name | string(255) | not null | Unique per team among non-deleted rows |
| provider | enum | not null | `aws_s3`, `cloudflare_r2`, `backblaze_b2`, `wasabi`, `gcs_interop`, `minio`, `s3_compatible` (FR-001) |
| endpoint | string(2048) | not null | Pre-filled from provider, editable (FR-002). Plain `http` allowed |
| region | string(64) | not null | |
| bucket | string(255) | not null | |
| pathPrefix | string(1024) | not null, default `""` | Destination folder prefix, normalized (no leading or trailing slash) |
| addressingStyle | enum | not null | `path` or `virtual` |
| credentialsCiphertext | text | nullable | AES-256-GCM over JSON `{accessKeyId, secretAccessKey}`; null when no credentials (R5) |
| credentialsIv | string(64) | nullable | |
| credentialsTag | string(64) | nullable | |
| credentialsKeyVersion | smallint | not null, default 1 | Allows a future dedicated key without a schema change (R5) |
| secretLast4 | string(4) | nullable | Last four characters of the secret access key, for display (spec Assumptions) |
| lastCheckedAt | timestamptz | nullable | |
| lastCheckResult | jsonb | nullable | `{ok, steps: [{name, ok, httpStatus?, message?}], checkedById}` |
| createdAt, updatedAt, deletedAt | timestamps | paranoid | Soft delete is blocked while any schedule uses the destination (FR-007) |

**Indexes**: `(teamId)`; unique `(teamId, name)` where `deletedAt IS NULL`.

**Validation**
- `endpoint`: must parse as an absolute `http` or `https` URL with a hostname. Cloud restrictions from R13 apply.
- `pathPrefix`: no `..` segments, no empty segments after normalization.
- `bucket`: must match the provider's bucket naming pattern for the chosen provider; otherwise the connection check reports the provider error unchanged.
- `credentialsCiphertext`: either all of the three credential columns are set or none are.

**Derived**: `hasCredentials` (ciphertext not null), `hasSecret`, `inUse` (any non-deleted schedule references it).

**State**: No state machine. The last connection check is stored, not enforced.

## BackupSchedule

Table `backup_schedules`. Belongs to the workspace, not to a person (FR-010).

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| id | UUID | PK | |
| teamId | UUID | FK teams, not null, indexed | |
| createdById | UUID | FK users, nullable, `ON DELETE SET NULL` | Kept after the creator leaves; the schedule still runs (FR-010) |
| destinationId | UUID | FK backup_destinations, not null, `ON DELETE RESTRICT` | Enforces FR-007 at the database level too |
| name | string(255) | not null | |
| folderPrefix | string(1024) | not null, default `""` | Optional extra prefix under the destination's `pathPrefix` (FR-008) |
| folderName | string(255) | not null | Slug of the name by default; editable (spec Assumptions) |
| folderPath | string(2048) | not null | Normalized `folderPrefix/folderName`, the value compared for FR-016 |
| collectionIds | UUID[] | not null, default `{}` | Empty means every non-personal collection in the workspace (FR-009) |
| frequency | enum | not null | `hourly`, `daily`, `weekly` (FR-008) |
| timeOfDay | string(5) | nullable | `HH:mm` in the workspace time zone; required for `daily` and `weekly` |
| dayOfWeek | smallint | nullable | 0 to 6; required for `weekly` |
| retentionCount | integer | not null, check 1 to 365 | FR-008 |
| includeAttachments | boolean | not null, default true | FR-008 |
| paused | boolean | not null, default false | |
| nextRunAt | timestamptz | not null | Dispatcher claims rows where `nextRunAt <= now()` (R1) |
| consecutiveFailures | integer | not null, default 0 | Reset by a successful run; notification at 3 (FR-015) |
| lastRunAt | timestamptz | nullable | |
| lastSuccessAt | timestamptz | nullable | |
| createdAt, updatedAt, deletedAt | timestamps | paranoid | |

**Indexes**
- `(teamId)`
- `(paused, nextRunAt)` for the dispatcher
- unique `(destinationId, folderPath)`, **not** partial on `deletedAt`. A deleted schedule's folder stays reserved so a later schedule cannot apply retention to its archives (decision recorded here; see the spec's edge case on same folder names).

**Validation (model and schema layer)**
- `collectionIds`: every id must exist in this team. Non-admin editors may include only collections they manage (FR-011) and the picker offers only collections they can see.
- `collectionIds` empty: only admins may create or keep such a schedule (FR-009).
- `timeOfDay`: `HH:mm`, 00:00 to 23:59. Not allowed for `hourly`.
- `dayOfWeek`: only for `weekly`.
- `hourly`: requires `PlanFeature.HourlyBackups` on cloud (FR-017).
- `folderPath`: derived from `folderPrefix` and `folderName`. Slugs contain lowercase letters, digits and hyphens.

**State**

```text
active ── pause ──► paused ── resume ──► active
  │                   │
  └── dispatcher ─────┴── if paused at due time: record run as skipped, advance nextRunAt
```

`nextRunAt` advances on every due time whether the run completes, fails, or is skipped. Run now does not change `nextRunAt`. Changing `timeOfDay`, `frequency`, `dayOfWeek` or the workspace time zone recomputes `nextRunAt` from the current time (spec edge case: the new zone applies from the next scheduled run).

## BackupRun

Table `backup_runs`. One row per scheduled run, manual run, or restore (spec Key Entities: Run).

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| id | UUID | PK | Also the Bull job id for idempotent enqueueing |
| teamId | UUID | FK teams, not null, indexed | |
| type | enum | not null | `scheduled`, `manual`, `restore` |
| scheduleId | UUID | FK backup_schedules, nullable, `ON DELETE SET NULL` | Null for restores |
| scheduleName | string(255) | nullable | Snapshot, so history stays readable after the schedule is deleted |
| destinationId | UUID | FK backup_destinations, nullable, `ON DELETE SET NULL` | |
| startedById | UUID | FK users, nullable, `ON DELETE SET NULL` | Null for scheduled runs (FR-041) |
| targetCollectionId | UUID | FK collections, nullable, `ON DELETE SET NULL` | Set for in-place restore |
| state | enum | not null | `running`, `complete`, `failed`, `skipped` (FR-014) |
| scheduledFor | timestamptz | nullable | The due time the dispatcher claimed |
| startedAt | timestamptz | not null | |
| finishedAt | timestamptz | nullable | |
| archivePath | string(2048) | nullable | Full object key in the destination (FR-019) |
| archiveSize | bigint | nullable | Bytes |
| verified | boolean | nullable | `true` when the manifest and checksums passed. `false` for archives without a manifest (FR-028). Null when not applicable |
| sourceLabel | enum | nullable | For restores: `schedule`, `upload`, `plain_export`, or null. Drives the "Created outside Scheduled Backups" label |
| error | text | nullable | Storage or validation message, verbatim where it came from a provider (FR-003, FR-013) |
| progress | jsonb | not null, default `{}` | Restores: `{pagesRestored, pagesTotal, attachmentsRestored, attachmentsTotal}` (FR-029). Runs: `{collections, documents, attachments}` |
| createdAt, updatedAt | timestamps | | No soft delete. Pruned after 90 days (FR-014) |

**Indexes**
- `(teamId, startedAt)` for history listing
- `(scheduleId, startedAt)` for a schedule's history
- unique partial `(scheduleId)` where `state = 'running' AND type IN ('scheduled', 'manual')` (FR-012)
- unique partial `(targetCollectionId)` where `state = 'running' AND type = 'restore'` (spec: restores of one collection never interleave)
- `(startedAt)` for the 90-day cleanup

**State machine**

```text
scheduled/manual:  running ──► complete
                       ├─────► failed      (error set; retention not run; consecutiveFailures++)
                       └─ (stale: no progress past timeout) ──► failed

scheduled:         (created as) skipped    (schedule paused at due time; no archive)

restore:           running ──► complete    (verified or unverified per sourceLabel)
                       ├─────► failed      (signature or checksum mismatch, cross-workspace refusal,
                       │                   or limit exceeded: nothing written)
                       └─────► failed      (partial failure after writes start: error set, progress kept)
```

**Transitions that must hold**
- `complete` for a scheduled run is written in the same transaction that resets `consecutiveFailures`, sets `lastSuccessAt`, and updates `Collection.lastBackedUpAt` for the archived collections.
- Retention runs only after the run has been set to `complete` (FR-013).
- A restore that fails verification stays `failed` with `archivePath` set, `verified = false`, and no document, collection or attachment row changed (SC-006).

## Collection (existing model, one new column)

| Field | Type | Notes |
|-------|------|-------|
| lastBackedUpAt | timestamptz, nullable | Set after a `complete` scheduled run that included the collection. Read by the Overview to show "Last backed up" (FR-038, spec User Story 6). Denormalized so Overview does not query runs for every viewer |

Migration: add nullable column. No backfill. Existing collections show nothing until their first scheduled run.

## Team preferences (existing `TeamPreference` map, two new keys)

| Key | Default | Who can change | Meaning |
|-----|---------|----------------|---------|
| `collectionManagersCanManageBackups` | `true` | admin | FR-032, FR-033 |
| `timezone` | `"UTC"` | admin | IANA name; schedule times are read in this zone (R12) |

Stored in the existing team preferences JSON, so no migration is needed.

## Relationships and deletion rules

| Parent | Child | On parent delete |
|--------|-------|------------------|
| Team | destinations, schedules, runs | Cascade with the team (teams are permanently deleted through the existing team cleanup) |
| User (creator, starter) | schedule.createdById, run.startedById | `SET NULL`, so schedules keep running after a user leaves (FR-010) |
| BackupDestination | schedule | `RESTRICT` (FR-007). Soft delete of a destination is refused in the command while a schedule references it |
| BackupSchedule | runs | `SET NULL`; the run keeps `scheduleName` as a snapshot |
| Collection | runs (target), `collectionIds` | Target is set null. `collectionIds` is cleaned when a collection is permanently deleted; a schedule left with no collections is paused and its creator and admins are notified (spec edge case; to confirm in tasks) |

## Retention of run history

`CleanupOldBackupRunsTask` (a daily `CronTask`, following `CleanupOldImportsTask`) deletes runs with `startedAt` older than 90 days (FR-014). Archives in destinations are never deleted by this task; only retention on successful runs deletes archives (FR-013).

## Migration plan

1. Create `backup_destinations`, `backup_schedules`, `backup_runs` with the constraints above.
2. Add `collections.lastBackedUpAt` (nullable).
3. No data migration. All three tables are new and empty.
4. Rollback: drop the three tables and the column. The team preference keys are ignored if present.

Migrations use `CREATE INDEX CONCURRENTLY` only where the table already has data. Here all indexes are created on empty tables, so the standard migration form applies. If the collections column is added to a large table, add it nullable with no default to avoid a table rewrite.
