# Data Model: Scheduled Backups

**Feature**: `001-scheduled-backups` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All new tables use UUID primary keys, `createdAt`/`updatedAt` timestamps, and a `teamId` foreign key to `teams` with `ON DELETE CASCADE`, following existing Sequelize models in `server/models/`. Migrations are created with `yarn sequelize migration:create`. Indexes are created in the same migration as their table (new tables are empty, so `CONCURRENTLY` is not needed).

---

## 1. BackupDestination (`backup_destinations`) — new

Model: `server/models/BackupDestination.ts` · Policy: `server/policies/backupDestination.ts` · Presenter: `server/presenters/backupDestination.ts`

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK |
| `teamId` | UUID → teams | no | Workspace owner (FR-006) |
| `createdById` | UUID → users | no | "Person who added it" (FR-009). `ON DELETE SET NULL` is not used; users are soft-deleted. |
| `name` | STRING(255) | no | Trimmed, 1–255 chars |
| `provider` | ENUM `BackupProvider` | no | `aws`, `r2`, `b2`, `wasabi`, `gcs`, `minio`, `other` |
| `endpoint` | STRING(2048) | no | Absolute `http`/`https` URL, no userinfo, query or fragment; validated by `BackupEndpointValidator` (FR-002, FR-003) |
| `region` | STRING(64) | no | Default `auto` for providers that ignore it |
| `bucket` | STRING(255) | no | S3 bucket naming rules (3–63 chars for AWS; lenient for others: `[a-z0-9.\-_]{1,255}`) |
| `prefix` | STRING(512) | no | Normalized by `BackupPathHelper` (may be empty string) |
| `forcePathStyle` | BOOLEAN | no | Pre-filled by provider, editable |
| `useServerCredentials` | BOOLEAN | no | Default `false`. `true` only if `!env.isCloudHosted && env.BACKUP_SERVER_CREDENTIALS_ENABLED` and actor is admin (FR-005) |
| `accessKeyId` | STRING(255) | yes | Required unless `useServerCredentials` |
| `secretAccessKey` | BLOB, `@Encrypted` | yes | Write-only; `@SkipChangeset`; required unless `useServerCredentials` (FR-008) |
| `secretLastFour` | STRING(4) | yes | Derived on write |
| `secretUpdatedAt` | DATE | yes | Set whenever a new secret is written |
| `lastCheckedAt` | DATE | yes | FR-004 |
| `lastCheckResult` | JSONB | yes | `BackupCheckResult` (see §7) |

**Indexes**: `(teamId)`.

**Validation rules**
- On create: `name`, `provider`, `endpoint`, `region`, `bucket` required; either (`accessKeyId` and `secretAccessKey`) or `useServerCredentials = true`.
- On update: omitted/empty `secretAccessKey` keeps the stored value (FR-007). Switching `useServerCredentials` to `false` requires a key pair (stored or provided). Changing `endpoint` or `bucket` resets `lastCheckedAt`/`lastCheckResult` so the UI prompts a re-check.
- Endpoint must pass `BackupEndpointValidator` at save (DNS + `validateIPAddress` with `ALLOWED_PRIVATE_IP_ADDRESSES`).
- Delete refused while any `BackupSchedule.destinationId` references it (FR-009); error lists names of schedules the actor can view and a count of the rest (US1 #8).

**Relationships**: `belongsTo Team`, `belongsTo User (createdBy)`, `hasMany BackupSchedule` (FK `ON DELETE RESTRICT`).

---

## 2. BackupSchedule (`backup_schedules`) — new

Model: `server/models/BackupSchedule.ts` · Policy: `server/policies/backupSchedule.ts` · Presenter: `server/presenters/backupSchedule.ts`

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK |
| `teamId` | UUID → teams | no | |
| `createdById` | UUID → users | no | Creator; schedule outlives their membership (FR-013) |
| `destinationId` | UUID → backup_destinations | no | `ON DELETE RESTRICT` |
| `name` | STRING(255) | no | |
| `collectionIds` | ARRAY(UUID) | no | Default `[]`; `[]` = whole workspace (FR-011). Always replaced, never mutated in place (AGENTS.md). |
| `folder` | STRING(512) | no | Normalized; defaults to unique `slugify(name)` at creation (research R9) |
| `folderKey` | STRING(1024) | no | Lowercased `<destination.prefix>/<folder>`; recomputed when folder changes |
| `frequency` | ENUM `BackupFrequency` | no | `hourly`, `daily`, `weekly` |
| `hour` | SMALLINT | yes | 0–23; required for daily/weekly |
| `weekday` | SMALLINT | yes | 0 (Sunday)–6; required for weekly |
| `minute` | SMALLINT | no | Default 0 (reserved; UI exposes hours only) |
| `retention` | SMALLINT | no | 1–365 |
| `includeAttachments` | BOOLEAN | no | Default `true` |
| `pausedAt` | DATE | yes | Non-null = paused |
| `nextRunAt` | DATE | yes | Next due instant (UTC); null while paused or unavailable |
| `lastRunAt` | DATE | yes | |
| `lastSuccessAt` | DATE | yes | |
| `consecutiveFailures` | INTEGER | no | Default 0 |
| `failureNotifiedAt` | DATE | yes | Set when the 3-failure notification is sent; cleared on success (FR-021) |

**Indexes**: `(teamId)`; unique `(destinationId, folderKey)`; `(nextRunAt) WHERE "pausedAt" IS NULL`; GIN `(collectionIds)` for "schedules containing collection X" lookups.

**Validation rules**
- `frequency = hourly` requires `PlanFeature.HourlyBackups` when cloud-hosted (edge case).
- `collectionIds` must reference active, non-personal collections in the same team at save time; empty list only by admins (FR-011).
- Non-admin create: actor must have `update` (manage) on every listed collection (FR-012).
- Non-admin update (FR-014): name/timing/retention/pause/resume/run allowed if actor manages ≥1 listed collection; added collection ids must all be managed by actor; removed ids must all be managed by actor; result must not be empty; `destinationId`/`folder` change or delete requires managing every listed collection.
- `folderKey` must be unique per destination and must not be a path prefix of, or prefixed by, another schedule's `folderKey` on the same destination (FR-018).
- Folder segments: reject `..`, `.`, empty segments, leading `/`, backslash, control characters (edge case).

**State transitions**

```text
          create
            │
            ▼
  ┌──────► active ──pause──► paused
  │          │  ▲              │
  │      due │  └──resume──────┘   (resume recomputes nextRunAt from now)
  │          ▼
  │   run created (BackupRun pending→running)
  │          │
  └──────────┘   nextRunAt advanced to first slot strictly after now
```

**Relationships**: `belongsTo Team`, `belongsTo User (createdBy)`, `belongsTo BackupDestination`, `hasMany BackupRun` (FK `ON DELETE SET NULL`).

---

## 3. BackupRun (`backup_runs`) — new

Model: `server/models/BackupRun.ts` · Policy: `server/policies/backupRun.ts` · Presenter: `server/presenters/backupRun.ts`

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK |
| `teamId` | UUID → teams | no | |
| `type` | ENUM `BackupRunType` | no | `backup`, `restore` |
| `trigger` | ENUM `BackupRunTrigger` | no | `scheduled`, `catchup`, `manual` (backups); `manual` (restores) |
| `scheduleId` | UUID → backup_schedules | yes | Backups only; `SET NULL` on schedule delete |
| `scheduleName` | STRING(255) | yes | Snapshot for history after deletion |
| `destinationId` | UUID → backup_destinations | yes | `SET NULL` |
| `createdById` | UUID → users | yes | Actor for Run now and restores; null for scheduled runs |
| `importId` | UUID → imports | yes | Restore-as-new: linked JSON import |
| `state` | ENUM `BackupRunState` | no | `pending`, `running`, `complete`, `failed`, `skipped` |
| `skipReason` | ENUM `BackupSkipReason` | yes | `paused`, `disabled`, `unavailable` |
| `error` | TEXT | yes | Normalized, secret-free, ≤2,000 chars of provider message |
| `archiveKey` | STRING(2048) | yes | Path in destination, or attachment key for uploads |
| `archiveSize` | BIGINT | yes | Bytes |
| `verified` | ENUM `BackupVerification` | yes | `verified`, `unverified` (admin override), `none` (no manifest) |
| `options` | JSONB | yes | Restore: `{ mode: "new" \| "in_place", targetCollectionId?, archivedCollectionId?, source: "destination" \| "upload", attachmentId?, allowUnverified? }` |
| `progress` | JSONB | yes | `{ documents: number, attachments: number }` |
| `summary` | JSONB | yes | Backup: `{ collectionIds, skippedCollectionIds }`; Restore: `{ created, restored, updated, unchanged, skipped: [{ id, title, reason }] }` (skipped list capped at 1,000 entries + count) |
| `startedAt` | DATE | yes | |
| `completedAt` | DATE | yes | Duration = `completedAt − startedAt` |

**Indexes**: `(scheduleId, createdAt DESC)`; `(teamId, type, createdAt DESC)`; **partial unique** `(scheduleId) WHERE state IN ('pending','running') AND "scheduleId" IS NOT NULL` (FR-017); `(createdAt)` for 90-day cleanup.

**State transitions**

```text
pending ──► running ──► complete
   │           └──────► failed
   └──► skipped  (paused / disabled / unavailable at due time; no archive written)
```

- `failed` increments `BackupSchedule.consecutiveFailures`; `complete` resets it and clears `failureNotifiedAt`.
- Runs stuck in `running` longer than `BACKUP_RUN_TIMEOUT` (default 6 h) are moved to `failed` by `ErrorTimedOutBackupRunsTask`.
- Rows older than 90 days in a terminal state are deleted by `CleanupOldBackupRunsTask` (FR-020).

---

## 4. Collection (`collections`) — modified

| Field | Type | Null | Notes |
|---|---|---|---|
| `lastBackedUpAt` | DATE | yes | Set on successful runs; cleared when no schedule covers the collection (FR-023, research R12) |

Presented by `presentCollection` to everyone who can read the collection.

---

## 5. Team preferences / flags — modified

| Item | Location | Type / default | Notes |
|---|---|---|---|
| `TeamPreference.ScheduledBackups` | `shared/types/team.ts` | boolean, default `true` | Admin-only toggle (FR-036) |
| `TeamPreference.ManagersCanSetUpBackups` | `shared/types/team.ts` | boolean, default `true` | Admin-only toggle (FR-036, FR-037) |
| `TeamPreference.Timezone` | `shared/types/team.ts` | IANA string, default unset → `UTC` | Workspace time zone (research R3); validated with `Intl.supportedValuesOf("timeZone")` |
| `TeamFlag.ScheduledBackups` | `server/models/Team.ts` | hidden flag | Cloud beta allow-list (research R13) |
| `PlanFeature.ScheduledBackups`, `PlanFeature.HourlyBackups` | `shared/types/plans.ts`, `shared/utils/PlanHelper.ts` | — | Hourly excluded from Business |

---

## 6. Notification / event types — modified

- `NotificationEventType.BackupFailed = "backups.failed"` (`shared/types/notifications.ts`). To avoid a schema change on `notifications`, the schedule is referenced through `Notification.data.backupScheduleId` (extending `NotificationData` with an optional field) and the notification links to Settings → Backups. `data` holds only non-secret context (schedule id and failure count).
- Server event union (`server/types.ts`): `BackupDestinationEvent` (`backupDestinations.create|update|delete`), `BackupScheduleEvent` (`backupSchedules.create|update|delete|run|pause|resume`), `BackupRunEvent` (`backupRuns.restore`, `backups.complete`). `data` contains `name` and changed field names; destination events never contain `secretAccessKey`.

---

## 7. Value objects (TypeScript, `shared/types/backups.ts`)

```ts
enum BackupProvider { AWS = "aws", R2 = "r2", B2 = "b2", Wasabi = "wasabi", GCS = "gcs", MinIO = "minio", Other = "other" }
enum BackupFrequency { Hourly = "hourly", Daily = "daily", Weekly = "weekly" }
enum BackupRunType { Backup = "backup", Restore = "restore" }
enum BackupRunState { Pending = "pending", Running = "running", Complete = "complete", Failed = "failed", Skipped = "skipped" }
enum BackupCheckStep { Write = "write", List = "list", Read = "read", Delete = "delete" }

interface BackupCheckStepResult {
  step: BackupCheckStep;
  status: "pass" | "fail" | "not_run";
  durationMs?: number;
  httpStatus?: number;
  code?: string;
  message?: string; // plain text, ≤ 2,000 chars, "Timed out" on timeout
}

interface BackupCheckResult { ok: boolean; checkedAt: string; steps: BackupCheckStepResult[] }
```

Provider presets (`shared/utils/BackupProviders.ts`): endpoint template + `forcePathStyle` default per provider (e.g. AWS `https://s3.{region}.amazonaws.com`, false; R2 `https://<account>.r2.cloudflarestorage.com`, true; MinIO `http://localhost:9000`, true). Presets only pre-fill (FR-002).

---

## 8. Archive (not persisted in the database)

Identified by its key in the destination: `<prefix>/<folder>/<YYYY-MM-DDTHHmmssZ>.zip`. Structure and manifest are specified in [contracts/archive-format.md](./contracts/archive-format.md).

---

## Entity relationship summary

```text
Team 1───* BackupDestination 1───* BackupSchedule 1───* BackupRun
  │                                      │ collectionIds[] ──► Collection (lastBackedUpAt)
  └─── preferences: ScheduledBackups, ManagersCanSetUpBackups, Timezone
BackupRun (restore) ──► Import (restore as new) ──► Collection/Documents
```
