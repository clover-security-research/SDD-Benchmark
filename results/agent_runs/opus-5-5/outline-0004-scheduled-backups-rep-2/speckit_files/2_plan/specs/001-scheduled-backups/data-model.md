# Data Model: Scheduled Backups

**Feature**: `001-scheduled-backups` | **Date**: 2026-12-12 | **Research**: [research.md](./research.md)

## Conventions

The new models follow the existing Sequelize conventions in `server/models/`:

- UUID primary keys.
- `teamId` foreign keys with `ON DELETE CASCADE`.
- `createdAt` / `updatedAt` columns.
- `deletedAt` where the model is a `ParanoidModel`.
- `static eventNamespace` so that `*WithCtx` writes produce audit events.

One migration file per table goes in `server/migrations/` (`YYYYMMDDHHmmss-create-backup-*.js`). Each migration runs inside a transaction.

---

## 1. BackupDestination (`backup_destinations`)

A workspace-owned connection to an S3-compatible bucket. Model: `server/models/BackupDestination.ts` (`ParanoidModel`, `eventNamespace = "backupDestinations"`).

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK |
| `teamId` | UUID → `teams.id` | no | Owning workspace (FR-007) |
| `createdById` | UUID → `users.id` | yes | Person who added it. `SET NULL` on user delete, after which only admins can manage it. |
| `name` | STRING(255) | no | 1–255 chars, trimmed |
| `provider` | ENUM `BackupProvider` | no | `aws`, `cloudflareR2`, `backblazeB2`, `wasabi`, `gcs`, `minio`, `other` (FR-001) |
| `endpoint` | STRING(2048) | no | Absolute `http(s)` URL. No userinfo, query or fragment. Trailing `/` removed (FR-002). |
| `region` | STRING(64) | no | e.g. `us-east-1`, `auto` |
| `bucket` | STRING(255) | no | S3 bucket naming rules (3–63 chars, `[a-z0-9.-]`, relaxed to allow `_` for non-AWS providers) |
| `prefix` | STRING(512) | no, default `""` | Normalized: no leading or trailing `/`, no `..` or empty segments, `[A-Za-z0-9!_.*'()/-]` only |
| `forcePathStyle` | BOOLEAN | no | Pre-filled by the provider |
| `accessKeyId` | STRING(255) | yes | Not secret; returned in full |
| `secretAccessKey` | BLOB, `@Encrypted` | yes | **Never presented** (FR-008) |
| `secretLast4` | STRING(4) | yes | Last 4 characters of the secret |
| `secretChangedAt` | DATE | yes | Set whenever the secret is set or cleared |
| `useServerCredentials` | BOOLEAN | no, default false | Only valid when self-hosted, the operator allows it, and an admin created or edited it (FR-004) |
| `lastCheckedAt` | DATE | yes | FR-003 |
| `lastCheckResult` | JSONB | yes | `{ ok: boolean, steps: CheckStep[] }` (see [contracts](./contracts/backup-destinations.md)). Error text is already truncated and redacted. |
| `createdAt`, `updatedAt`, `deletedAt` | DATE | | |

**Indexes**: `(teamId)` where `deletedAt IS NULL`.

**Validation rules**:

- Credentials: `accessKeyId` and `secretAccessKey` are both present, or both absent with `useServerCredentials = true`. Absent keys are refused when `env.isCloudHosted` or `!env.BACKUP_ALLOW_SERVER_CREDENTIALS`, or when the actor is not an admin (FR-004).
- `(endpoint host, bucket)` must not match Outline's own storage (FR-005, research R4).
- Endpoint: the scheme is `http` or `https`. The host must not be a literal disallowed IP at save time; addresses are checked again for every request (FR-006).
- Secret on update (FR-009):
  - An empty or omitted `secretAccessKey` keeps the stored value.
  - If the normalized endpoint host or the bucket changes, the request must include a new `secretAccessKey`, or switch to `useServerCredentials` where that is allowed. Otherwise it fails with `ValidationError("Enter the secret access key again because the endpoint or bucket changed.")`.
  - `secretLast4` and `secretChangedAt` are recomputed only when the secret changes.
- Delete (FR-010): refused when any non-deleted `BackupSchedule` references the destination. The error names those schedules.

**Relationships**: `belongsTo Team`, `belongsTo User (createdBy)`, `hasMany BackupSchedule`.

---

## 2. BackupSchedule (`backup_schedules`)

A workspace-owned plan to back up collections to a destination. Model: `server/models/BackupSchedule.ts` (`ParanoidModel`, `eventNamespace = "backupSchedules"`).

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK |
| `teamId` | UUID → `teams.id` | no | |
| `createdById` | UUID → `users.id` | yes | `SET NULL` on hard delete. Runs never depend on this user (FR-018, FR-019). |
| `backupDestinationId` | UUID → `backup_destinations.id` | no | `RESTRICT` on delete |
| `name` | STRING(255) | no | |
| `slug` | STRING(80) | no | `slugify(name)` plus a 6-char suffix, set at creation and never changed |
| `prefix` | STRING(512) | no, default `""` | Optional extra folder. Same normalization as the destination prefix. |
| `collectionIds` | ARRAY(UUID) | no, default `{}` | Empty means the whole workspace (admin only, FR-012). Always replaced, never mutated in place. |
| `frequency` | ENUM `BackupFrequency` | no | `hourly`, `daily`, `weekly` |
| `timeOfDay` | STRING(5) | yes | `HH:mm`, 24h. Required for daily and weekly. |
| `weekday` | SMALLINT | yes | 0 (Sun) – 6 (Sat). Required for weekly. |
| `timezone` | STRING(64) | no | IANA zone, `zodTimezone()`. Defaults to the creator's `timezone` or `UTC`. |
| `retention` | INTEGER | no | 1–365 (FR-011) |
| `includeAttachments` | BOOLEAN | no, default true | |
| `pausedAt` | DATE | yes | Non-null means paused |
| `nextRunAt` | DATE | no | Computed by `BackupScheduleHelper.nextRunAt` (R8) |
| `lastRunAt` | DATE | yes | Start time of the last run |
| `lastSuccessAt` | DATE | yes | |
| `consecutiveFailures` | INTEGER | no, default 0 | FR-023 |
| `failureNotifiedAt` | DATE | yes | Set once per failure streak, cleared on success |
| `reviewRequiredAt` | DATE | yes | FR-018 flag |
| `reviewReason` | STRING(32) | yes | `creatorSuspended`, `creatorDeleted`, `creatorLostAccess` |
| `createdAt`, `updatedAt`, `deletedAt` | DATE | | |

**Derived**:

- `folder` is `joinSegments(destination.prefix, prefix || slug)`.
- `isWholeWorkspace` is `collectionIds.length === 0`.

**Indexes**:

- `(teamId)`.
- `(backupDestinationId)`.
- `(nextRunAt)` where `deletedAt IS NULL`. The scheduler uses it.
- GIN `(collectionIds)` for collection-status lookups and permission filters.

**Validation rules**:

- Frequency fields: `hourly` requires `BackupFeatureHelper.hourlyAllowed(team)` (FR-025). `daily` requires `timeOfDay`. `weekly` requires `timeOfDay` and `weekday`.
- Collections (FR-012, FR-013):
  - Every id in `collectionIds` must be an active, non-personal collection in the team.
  - Non-admins may only *add* ids they manage.
  - Non-admins may never save an empty list.
- Folder isolation (FR-016): the folder must not equal, contain or be contained in another non-deleted schedule's folder on the same destination. The check runs under an advisory lock (R12).
- Field-level authorization on update (FR-014, FR-015): changing `backupDestinationId` or `prefix`, removing an id the actor does not manage, and deletion all require an admin or someone who manages every collection.
- Recomputing `nextRunAt`: on create, and on update of `frequency`, `timeOfDay`, `weekday` or `timezone`. Resume does not recompute it unless it is in the past, in which case it is set to the next future slot.

**State transitions**:

```text
active ──pause──▶ paused ──resume──▶ active
active/paused ──delete──▶ deleted (soft)
consecutiveFailures: success → 0; failure → +1; at 3 (and failureNotifiedAt null) → notify, set failureNotifiedAt
reviewRequiredAt: set by creator suspension/deletion/access loss → cleared by `backupSchedules.acknowledgeReview`
```

**Relationships**: `belongsTo Team`, `belongsTo BackupDestination`, `belongsTo User (createdBy)`, `hasMany BackupRun`.

---

## 3. BackupRun (`backup_runs`)

One backup or restore execution. Model: `server/models/BackupRun.ts` (`IdModel`, not paranoid, `eventNamespace = "backupRuns"`).

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK |
| `teamId` | UUID → `teams.id` | no | |
| `type` | ENUM `BackupRunType` | no | `backup`, `restore` |
| `trigger` | ENUM `BackupRunTrigger` | no | `schedule`, `manual` (Run now), `restore` |
| `backupScheduleId` | UUID → `backup_schedules.id` | yes | Null for restores. `SET NULL` on hard delete. |
| `backupDestinationId` | UUID → `backup_destinations.id` | yes | Source for restores, target for backups |
| `createdById` | UUID → `users.id` | yes | Null for scheduled runs |
| `state` | ENUM `BackupRunState` | no | `pending`, `running`, `complete`, `failed`, `skipped` |
| `skipReason` | STRING(32) | yes | `paused`, `disabled` |
| `archiveKey` | STRING(2048) | yes | Object key in the destination (backup), or the source key (restore from destination) |
| `sourceAttachmentId` | UUID → `attachments.id` | yes | Uploaded archive (restore from upload) |
| `size` | BIGINT | yes | Bytes written or read |
| `error` | TEXT | yes | Plain text, at most 4096 chars, secret redacted |
| `verification` | ENUM `BackupVerification` | yes | `verified`, `failed`, `unsigned` (restores only, FR-036, FR-037) |
| `mode` | ENUM `BackupRestoreMode` | yes | `newCollection`, `inPlace` |
| `sourceCollectionId` | UUID | yes | Archived collection id chosen for an in-place restore. Not an FK. |
| `targetCollectionId` | UUID → `collections.id` | yes | In-place target, or the created collection |
| `importId` | UUID → `imports.id` | yes | For new-collection restores (R14) |
| `includedCollectionIds` | ARRAY(UUID) | no, default `{}` | Collections actually backed up |
| `skippedCollectionIds` | ARRAY(UUID) | no, default `{}` | Deleted or personal at run time |
| `progress` | JSONB | no, default `{}` | `{ pagesRestored, attachmentsRestored }` |
| `summary` | JSONB | yes | `{ restored, updated, created, copied, skipped, urlIdChanged }` (FR-039) |
| `startedAt` | DATE | yes | |
| `finishedAt` | DATE | yes | duration = `finishedAt - startedAt` |
| `createdAt`, `updatedAt` | DATE | | |

**Indexes**:

- `(backupScheduleId, createdAt DESC)` for run history.
- `(teamId, createdAt)` for cleanup.
- GIN `(includedCollectionIds)` for "Last backed up".
- **Partial unique** `(backupScheduleId) WHERE type='backup' AND state IN ('pending','running')` (FR-017).
- **Partial unique** `(targetCollectionId) WHERE type='restore' AND state IN ('pending','running')` (FR-039).

**State transitions**:

```text
backup:  pending ──task starts──▶ running ──upload+retention ok──▶ complete
                                       └──any error / size limit──▶ failed (no retention)
         (scheduler, paused/disabled) ──▶ skipped (terminal, never runs)
restore: pending ──▶ running ──verify fails──▶ failed (verification=failed, nothing written)
                            ├──apply ok──▶ complete (summary)
                            └──error mid-way──▶ failed (progress kept, pages already restored stay)
pending/running older than timeout ──ErrorTimedOutBackupRunsTask──▶ failed ("Timed out")
```

The terminal states are `complete`, `failed` and `skipped`. A terminal run is never moved to another state: handlers reload the run under `LOCK.NO_KEY_UPDATE` and return early if it is already terminal. Runs are kept for 90 days (`CleanupOldBackupRunsTask`, FR-022).

---

## 4. Archive (stored in the customer's bucket, not in the database)

The archive is a zip at `<destination.prefix>/<schedule.prefix | schedule.slug>/<YYYYMMDDTHHmmssZ>.zip` (FR-027).

```text
metadata.json                       { exportVersion: 2, version, createdAt, createdById: null, createdByEmail: null }
<Collection Name>.json              CollectionJSONExport (existing shape, server/types.ts)
<attachment.key>                    attachment bytes (only when includeAttachments)
outline-backup/manifest.json        BackupManifest (canonical JSON)
outline-backup/manifest.sig         lowercase hex HMAC-SHA256(manifest.json bytes)
```

`BackupManifest` (`shared/types/backups.ts`):

| Field | Type | Notes |
|---|---|---|
| `formatVersion` | `1` | Manifest format |
| `exportVersion` | `2` | JSON export format version |
| `workspaceId` | UUID | Must equal the restoring team |
| `scheduleId` | UUID | |
| `runId` | UUID | |
| `createdAt` | ISO string | Run time |
| `collectionIds` | UUID[] | Collections contained |
| `files` | `{ path, size, sha256 }[]` | Every entry except the two `outline-backup/` files, sorted by `path` |

The verification rules are listed in [contracts/archive-format.md](./contracts/archive-format.md).

---

## 5. Workspace backup settings (existing `teams.preferences` JSONB)

| Preference | Enum key | Default | Notes |
|---|---|---|---|
| Enable scheduled backups | `TeamPreference.ScheduledBackups` | `true` | When off, no runs start (FR-043, US8.1) |
| Collection managers can set up backups | `TeamPreference.BackupsManagersCanSetUp` | `true` | When off, only admins can see or use destinations, schedules and destination restores |

Hidden flag: `TeamFlag.ScheduledBackupsBeta` (cloud beta gating, FR-044).

## 6. Changes to existing models and types

| Location | Change |
|---|---|
| `shared/types/plans.ts`, `shared/utils/PlanHelper.ts` | Add `PlanFeature.ScheduledBackups` (Business, Enterprise) and `PlanFeature.HourlyBackups` (Enterprise) |
| `shared/types/team.ts`, `shared/constants.ts` | Two new `TeamPreference` keys and their defaults |
| `server/models/Team.ts` | `TeamFlag.ScheduledBackupsBeta` |
| `shared/types/notifications.ts` | `NotificationEventType.BackupFailed`, `BackupNeedsReview`; `NotificationData` gains an optional `backupScheduleId` |
| `shared/types/backups.ts` (new) | Enums `BackupProvider`, `BackupFrequency`, `BackupRunType`, `BackupRunTrigger`, `BackupRunState`, `BackupVerification`, `BackupRestoreMode`; interfaces `BackupManifest`, `BackupCheckStep` |
| `server/types.ts` | `BackupDestinationEvent`, `BackupScheduleEvent`, `BackupRunEvent`, `BackupRestoreEvent` added to the `Event` union. `JSONExportMetadata.exportVersion` accepts `1 \| 2`. |
| `shared/utils/EventHelper.ts` | New names added to `AUDIT_EVENTS` |
| `server/models/Import.ts` (`scratch` type) | `scratch` may carry `{ backupDestinationId, archiveKey }` instead of `storageKey`. Readers accept both shapes (R14). |
| `server/env.ts` | `SCHEDULED_BACKUPS_ENABLED`, `BACKUP_ALLOW_SERVER_CREDENTIALS`, `BACKUP_ALLOW_PRIVATE_ENDPOINTS`, `BACKUP_MAX_ARCHIVE_SIZE` |

## 7. Client models (MobX, `app/models/`)

- `BackupDestination`: presented fields only, with no secret field. It exposes `hasSecret`, `secretLast4` and `secretChangedAt`.
- `BackupSchedule`: includes the computed `isPaused`, `isWholeWorkspace` and `nextRunAt`. Its relation is `@Relation(() => BackupDestination)`.
- `BackupRun`: drives run history and restore progress.

Each model has a store, registered in `app/stores/RootStore.ts`: `BackupDestinationsStore`, `BackupSchedulesStore` and `BackupRunsStore`. `BackupRunsStore` also holds a keyed map `collectionStatus: ObservableMap<collectionId, Date | null>`, fetched with `KeyedCoalescedFetch`.
