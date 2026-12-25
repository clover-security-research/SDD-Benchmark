# Data Model: Scheduled Backups

**Feature**: `001-scheduled-backups` | **Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Column names are shown in `snake_case` as stored in PostgreSQL. Sequelize models use `camelCase` attributes, following `server/models/`. Primary keys are UUIDs, as in other Outline tables. Every table carries `createdAt` and `updatedAt`. Tables that hold workspace data also have `teamId` with a foreign key to `teams`.

## Entity: BackupDestination (`backup_destinations`)

A named, workspace-owned S3-compatible location (spec: Key Entities).

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID | Primary key |
| `teamId` | UUID | Workspace owner (FK `teams`, required) |
| `name` | string(255) | Required, unique per workspace |
| `provider` | enum-like string | Label only (`aws`, `r2`, `b2`, `minio`, `other`). Pre-fills endpoint and addressing style (FR-002) |
| `endpoint` | string(2048) | Absolute `http` or `https` URL. Editable after pre-fill (FR-002) |
| `region` | string(64) | Required |
| `bucket` | string(255) | Required |
| `prefix` | string(1024) | Optional folder prefix, no leading or trailing slash after normalization |
| `forcePathStyle` | boolean | Addressing style option |
| `accessKeyId` | bytea (encrypted) | Optional. Stored with `Encrypted`. Never returned in full (FR-008) |
| `secretAccessKey` | bytea (encrypted) | Optional. Stored with `Encrypted`. Never returned in full (FR-008) |
| `lastCheckedAt` | timestamp | Set by the connection check (spec: Key Entities) |
| `lastCheckResult` | JSONB | `{ ok: boolean, steps: [{ name, ok, status?, body? }] }`, body truncated (FR-003) |
| `deletedAt` | timestamp | Soft delete (ParanoidModel). Deletion is refused while any schedule uses it (FR-007) |
| `createdById` | UUID | FK `users`, set null on delete. Audit only; does not gate access (FR-005) |

**Validation rules**

- `name`, `endpoint`, `region`, `bucket` are required; `endpoint` must parse as an absolute URL with `http:` or `https:` (plain `http` allowed, spec assumption).
- An access key without a secret, or a secret without an access key, is rejected. Both empty means "use server environment credentials" (FR-004).
- On update, an empty `secretAccessKey` keeps the saved value (FR-006).
- `prefix` must not contain `..` segments and is normalized to remove leading and trailing slashes.

**Derived (presenter) fields**

- `hasCredentials: boolean`.
- `secretHint: string | null`: last four characters only, when a secret is saved (FR-008).
- `inUse` is computed by the delete path, not stored.

**Indexes**

- Unique `(teamId, name)` where `deletedAt IS NULL`.
- Index on `(teamId)`.

## Entity: BackupSchedule (`backup_schedules`)

A named plan owned by the workspace (spec: Key Entities, FR-009 to FR-013).

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID | Primary key |
| `teamId` | UUID | Workspace (FK `teams`, required) |
| `name` | string(255) | Required, unique per workspace among non-deleted schedules |
| `destinationId` | UUID | FK `backup_destinations`, required. Restrict delete while referenced (FR-007) |
| `folder` | string(255) | Optional extra folder name, validated as a single path segment (no `/`, not `.` or `..`) |
| `frequency` | enum string | `hourly`, `daily`, `weekly` (FR-009) |
| `timeOfDay` | string(5) | `HH:mm` in workspace time zone. Required for `daily` and `weekly` |
| `dayOfWeek` | smallint | 0 to 6, required for `weekly` |
| `retention` | integer | 1 to 365 inclusive (FR-009) |
| `includeAttachments` | boolean | Default true (FR-009) |
| `allCollections` | boolean | True means the whole workspace (excluding personal collections, FR-010). Only admins may set it (FR-010) |
| `paused` | boolean | Default false (FR-018) |
| `nextRunAt` | timestamp | UTC. Recomputed after each due time and on edit (see Scheduling rules) |
| `lastRunAt` | timestamp | Start time of the most recent run |
| `consecutiveFailures` | integer | Default 0. Reset on success. Alert at exactly 3 (FR-017) |
| `createdById` | UUID | FK `users`, set null on delete. Creator may leave without affecting runs (FR-011) |
| `updatedById` | UUID | FK `users`, set null on delete |
| `deletedAt` | timestamp | Soft delete |

**Join table: `backup_schedule_collections`**

| Field | Type | Notes |
|-------|------|-------|
| `scheduleId` | UUID | FK `backup_schedules`, cascade delete |
| `collectionId` | UUID | FK `collections`, cascade delete |

Primary key `(scheduleId, collectionId)`. When `allCollections` is true, this table is empty. A collection that is deleted later is left out of the next run (edge case); the join row is removed by cascade.

**Validation rules**

- A schedule has either at least one collection or `allCollections = true`. An empty collection list on save is stored as `allCollections = true` (spec scenario 5), and only an admin may save that form.
- A non-admin editor may add only collections they manage (`CollectionPermission.Admin`), FR-013. Removing collections is allowed for any manager of a collection in the schedule.
- `hourly` requires `env.isCloudHosted === false` or team plan `Enterprise` (FR-037).
- `folder` may be empty; then archives go directly under `<prefix>/`.
- The schedule's exact archive folder is `<destination.prefix>/<folder>/` (or `<destination.prefix>/` when `folder` is empty), used for retention (FR-015, FR-019).

**Scheduling rules**

- `nextRunAt` is computed in the workspace time zone (default UTC) from `frequency`, `timeOfDay`, `dayOfWeek`, then stored in UTC.
- When a run is due and `paused` is true, a `backup_runs` row with state `skipped` (reason `paused`) is written, and `nextRunAt` advances (FR-018).
- When a run completes or fails, `nextRunAt` advances to the next future due time (never to a past one, so missed hours do not produce a burst).

**Derived (presenter) fields**

- `lastRun` summary (state, startedAt, size) and `nextRunAt`.
- `collectionIds` (empty when `allCollections`).

**Indexes**

- Unique `(teamId, name)` where `deletedAt IS NULL`.
- Index on `(nextRunAt)` where `deletedAt IS NULL AND paused = false` (used by the hourly sweep).
- Index on `(destinationId)`.

## Entity: BackupRun (`backup_runs`)

One execution of a schedule, or one restore (spec: Key Entities, FR-016).

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID | Primary key |
| `teamId` | UUID | Workspace (FK `teams`) |
| `kind` | enum string | `backup` or `restore` |
| `scheduleId` | UUID | FK `backup_schedules`, nullable (restores from uploads have no schedule). Cascade delete with schedule |
| `destinationId` | UUID | FK `backup_destinations`, nullable (uploads have none) |
| `state` | enum string | `running`, `complete`, `failed`, `skipped` |
| `reason` | string(64) | For `skipped`: `paused`. For `failed`: short code such as `provider_error`, `oversize`, `no_collections`, `stale`, `verification_failed` |
| `error` | text | Provider or internal error text, bounded (FR-003 style), never includes secrets (FR-008) |
| `trigger` | enum string | `schedule`, `manual`, `restore` |
| `startedAt` | timestamp | Set when inserted |
| `finishedAt` | timestamp | Set on terminal state |
| `archiveKey` | string(2048) | Object key of the written archive (backup) or the archive read (restore) |
| `archiveSize` | bigint | Bytes |
| `verification` | enum string | `verified`, `unverified` (no manifest, FR-024), `failed`. Null until known |
| `manifestSignature` | string(128) | Copy of the stored signature for audit, optional |
| `progress` | JSONB | Restore only: `{ pagesRestored, pagesTotal, attachmentsRestored, attachmentsTotal }` (FR-032) |
| `summary` | JSONB | Restore only: `{ collectionId, skipped: [{ documentId, reason }], created, updated, restored }` (FR-027, FR-032) |
| `createdById` | UUID | FK `users`, set null (the requesting user for manual runs and restores; null for scheduled runs) |

**State transitions**

```text
          (insert)
             │
   ┌─────────┼──────────────┐
   ▼         ▼              ▼
running   skipped       (no row for other cases)
   │       (paused)
   ├──► complete
   └──► failed
```

- `running` → `complete` when the upload succeeds and retention has finished (retention failure is logged and does not change the run state, but is reported in `error`).
- `running` → `failed` on any error before upload completes. Partial objects are deleted; retention does not run (spec edge case).
- `running` → `failed` (reason `stale`) when the sweep finds a `running` row older than the stale timeout (research.md Decision 9).
- `skipped` is terminal and written immediately; no `running` state is used.

**Constraints and indexes**

- Partial unique index on `(scheduleId) WHERE state = 'running'` (FR-014). This is the single guard against concurrent runs.
- Index on `(scheduleId, startedAt DESC)` for run history.
- Index on `(teamId, startedAt)` for workspace views and the 90-day cleanup.
- Retention: rows older than 90 days are deleted by `CleanupOldBackupRunsTask` (FR-016).

## Entity: Archive (object in the destination, not a table)

- **Location**: `<prefix>/<folder>/<YYYY-MM-DDTHHmmssZ>.zip`, where the timestamp is the UTC run time (FR-019). Example: `nightly/2026-12-24T020000Z.zip`.
- **Contents**: described in [contracts/archive-format.md](./contracts/archive-format.md).
- **Listing**: listing is done live against the destination (no table). Each listed object is shown with schedule name (from the folder name and the matching `backup_runs` row when available), size and time (FR-025).

## Team preferences (changes to existing `teams.preferences` JSONB)

| Key | Type | Default | Who can change | Notes |
|-----|------|---------|----------------|-------|
| `collectionManagersCanBackup` (`TeamPreference.CollectionManagersCanBackup`) | boolean | `true` | Admins, through the team preferences API | FR-034 |
| `scheduledBackupsEnabled` | boolean | unset | Operators only (server script), not writable through the team update API | Cloud per-workspace flag (FR-038). Unset means the instance default applies |

## Relationships

- `BackupDestination` 1 — N `BackupSchedule` (restrict delete while any non-deleted schedule references it).
- `BackupSchedule` N — N `Collection` (through `backup_schedule_collections`, empty when `allCollections`).
- `BackupSchedule` 1 — N `BackupRun`.
- `BackupDestination` 1 — N `BackupRun` (for runs against the destination, including restores).
- `Team` 1 — N of each of the above.
- `User` 1 — N `BackupSchedule` as creator, `BackupRun` as requester (both set null on user delete).

## Validation summary from requirements

| Requirement | Enforced by |
|-------------|-------------|
| FR-001 destination fields | Model columns and API schema |
| FR-002 endpoint editable | Client keeps user-edited endpoint; server accepts any absolute http(s) URL |
| FR-006 empty secret keeps saved secret | Update command merges fields |
| FR-007 no delete while in use | Delete command checks for schedules |
| FR-008 secret masking, never logged | Presenter `secretHint`; log sanitizer and audit field filter |
| FR-009 retention 1 to 365 | Schema validation and model validator |
| FR-010 whole workspace, admins only | Policy check on `allCollections` |
| FR-013 manager scope | Policy check on collection add |
| FR-014 one run in progress | Partial unique index |
| FR-016 90-day history | `CleanupOldBackupRunsTask` |
| FR-018 paused skipped | Due-time handler writes `skipped` |
| FR-027 target-only restore | Restore command, research.md Decision 11 |
