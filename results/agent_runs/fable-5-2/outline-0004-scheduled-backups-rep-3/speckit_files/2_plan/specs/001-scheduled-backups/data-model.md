# Data Model: Scheduled Backups

**Feature**: `001-scheduled-backups` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All new tables use UUID primary keys, `createdAt`/`updatedAt`, and Sequelize models in `server/models/` built on the existing base classes (`IdModel`/`ParanoidModel`) with `createWithCtx`/`updateWithCtx`/`destroyWithCtx` for audit events. Migrations are generated with `yarn sequelize migration:create --name=<name>`; indexes on existing large tables are created concurrently.

## Overview

```text
teams ─┬─< backup_destinations ─┬─< backup_schedules ─┬─< backup_schedule_collections >── collections
       │                        │                     ├─< backup_runs (type = backup)
       │                        │                     └─< backup_archives
       │                        └─< backup_archives
       └─< backup_runs (type = restore) ──> collections (target), attachments (upload), imports
```

---

## backup_destinations (`BackupDestination`)

A storage bucket connected by the workspace.

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | UUID | no | PK |
| `teamId` | UUID | no | FK `teams`, cascade delete |
| `createdById` | UUID | yes | FK `users`, set null on delete. "The person who added it". |
| `name` | STRING(100) | no | |
| `provider` | STRING | no | `BackupProvider`: `s3`, `r2`, `b2`, `wasabi`, `gcs`, `minio`, `other` |
| `endpoint` | STRING(2048) | yes | Required for `access_key` mode; null in `server` mode (instance endpoint is used) |
| `region` | STRING(64) | no | |
| `bucket` | STRING(255) | no | |
| `prefix` | STRING(512) | no | Normalised, no leading or trailing slash, default `""` |
| `forcePathStyle` | BOOLEAN | no | |
| `credentialMode` | STRING | no | `BackupCredentialMode`: `access_key`, `server` |
| `accessKeyId` | STRING(255) | yes | Required for `access_key` |
| `secretAccessKey` | BLOB | yes | `@Encrypted`, `@SkipChangeset`; never presented |
| `credentialsUpdatedAt` | DATE | no | Set when key id, secret or mode changes |
| `lastCheckedAt` | DATE | yes | |
| `lastCheckResult` | JSONB | yes | `BackupCheckResult` (below) |
| `accessLostAt` | DATE | yes | FR-031 mark; null after an admin dismisses it |
| `accessLostReason` | STRING | yes | `suspended`, `removed`, `stopped_managing` |

**Indexes**: `(teamId)`.

**Validation**

- `endpoint`: `http:` or `https:` only; no credentials, query or fragment in the URL; hostname required; resolved addresses pass the outbound rule (research R3) at save and on every connection.
- `prefix`: split on `/`; no empty, `.` or `..` segments; no backslash or control characters; at most 512 characters.
- `bucket`: 3 to 255 characters, no `/`.
- `access_key` mode requires `accessKeyId` and a secret (on create; on update see below). `server` mode requires the gate in research R5 and forbids key fields.
- Must not be the instance's own storage (research R5).
- Update: empty secret keeps the saved one unless `endpoint` or `credentialMode` changed.
- Delete: refused while any live schedule references it.

**`BackupCheckResult`**

```ts
interface BackupCheckStep {
  step: "write" | "list" | "read" | "delete";
  status: "passed" | "failed" | "not_run";
  error?: BackupStorageError;
}

interface BackupStorageError {
  httpStatus?: number;
  code?: string;    // storage-service code, only when recognised
  message: string;  // bounded plain text
}
```

---

## backup_schedules (`BackupSchedule`, paranoid)

A recurring backup definition. Soft-deleted so that archives and history stay attributable.

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | UUID | no | PK |
| `teamId` | UUID | no | FK `teams`, cascade |
| `createdById` | UUID | yes | FK `users`, set null |
| `destinationId` | UUID | no | FK `backup_destinations`, **restrict** delete |
| `name` | STRING(100) | no | |
| `scope` | STRING | no | `BackupScope`: `workspace`, `collections`. Explicit, never inferred from an empty list. |
| `folder` | STRING(255) | no | Resolved folder under the destination prefix (validated prefix, or slug of the name at creation) |
| `frequency` | STRING | no | `BackupFrequency`: `hourly`, `daily`, `weekly` |
| `hour` | SMALLINT | yes | 0–23, required for daily and weekly |
| `minute` | SMALLINT | no | 0–59 (minute past the hour for hourly), default 0 |
| `weekday` | SMALLINT | yes | 0 (Sunday) – 6, required for weekly |
| `retentionCount` | INTEGER | no | 1–365 |
| `includeAttachments` | BOOLEAN | no | default true |
| `pausedAt` | DATE | yes | |
| `nextRunAt` | DATE | yes | UTC instant of the next occurrence; null only while the feature is off for the team |
| `lastRunAt` | DATE | yes | Start of the most recent non-skipped run |
| `lastSuccessAt` | DATE | yes | |
| `consecutiveFailures` | INTEGER | no | default 0; reset on success |
| `accessLostAt` | DATE | yes | FR-031 mark |
| `accessLostReason` | STRING | yes | |
| `deletedAt` | DATE | yes | |

**Indexes**

- `(teamId)`.
- `(nextRunAt)` where `deletedAt IS NULL` — scheduler scan.
- Unique `(destinationId, lower(folder))` where `deletedAt IS NULL` — FR-025.
- `(destinationId)`.

**Validation**

- `scope = workspace` ⇒ no rows in `backup_schedule_collections`; admin-only for every action.
- `scope = collections` ⇒ at least one collection at create and after any edit by a non-admin. Collections must be in the team, active and not personal.
- `folder`: same segment rules as a destination prefix; on the same destination no live schedule's folder may equal, contain or be contained by another's.
- `frequency = hourly` only where allowed (research R12).
- Any change to `frequency`, `hour`, `minute`, `weekday` or `pausedAt` recomputes `nextRunAt`.

**State**

```text
active ──pause──▶ paused ──resume──▶ active
   │                                   │
   └────────────── delete ─────────────┴──▶ deleted (soft)
```

---

## backup_schedule_collections (`BackupScheduleCollection`)

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | UUID | no | PK |
| `backupScheduleId` | UUID | no | FK `backup_schedules`, cascade |
| `collectionId` | UUID | no | FK `collections`, cascade (hard delete only; soft-deleted and archived collections keep their row and are skipped at run time) |

**Indexes**: unique `(backupScheduleId, collectionId)`; `(collectionId)`.

A schedule whose every listed collection is deleted or archived fails its run with a clear message. It never becomes a whole-workspace backup.

---

## backup_runs (`BackupRun`)

One backup or restore attempt. History; kept 90 days.

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | UUID | no | PK |
| `teamId` | UUID | no | FK `teams`, cascade |
| `type` | STRING | no | `BackupRunType`: `backup`, `restore` |
| `trigger` | STRING | no | `scheduled`, `manual` |
| `state` | STRING | no | `BackupRunState`: `queued`, `running`, `complete`, `failed`, `skipped` |
| `backupScheduleId` | UUID | yes | FK `backup_schedules`, set null. Backups only. |
| `backupDestinationId` | UUID | yes | FK `backup_destinations`, set null |
| `backupArchiveId` | UUID | yes | FK `backup_archives`, set null. Written archive (backup) or chosen archive (restore). |
| `userId` | UUID | yes | FK `users`, set null. Who started it; null for scheduled runs. |
| `scheduledFor` | DATE | yes | The occurrence this run answers; null for manual runs and restores |
| `archiveKey` | STRING(1024) | yes | Full object key; for display in history |
| `archiveSize` | BIGINT | yes | |
| `collectionIds` | ARRAY(UUID) | no | Collections contained (backup) or found in the archive (restore) |
| `skippedCollectionIds` | ARRAY(UUID) | no | Deleted or archived collections skipped by a backup |
| `error` | JSONB | yes | `BackupStorageError` shape, or `{ message }` for non-storage failures |
| `warning` | STRING(500) | yes | For example a retention deletion that failed |
| `skipReason` | STRING | yes | `paused`, `overlap` |
| `verification` | STRING | yes | `BackupVerification`: `verified`, `failed`, `unverified`. Restores only. |
| `restoreMode` | STRING | yes | `BackupRestoreMode`: `new_collection`, `in_place` |
| `targetCollectionId` | UUID | yes | FK `collections`, set null. In-place target. |
| `sourceCollectionId` | UUID | yes | The archived collection chosen from a multi-collection archive (no FK: may not exist here) |
| `attachmentId` | UUID | yes | FK `attachments`, set null. Uploaded or staged archive. |
| `importId` | UUID | yes | FK `imports`, set null. Restore as new collection. |
| `progress` | JSONB | yes | `{ documents: number; attachments: number; totalDocuments?: number }` |
| `summary` | JSONB | yes | `BackupRestoreSummary` (below) |
| `startedAt` | DATE | yes | |
| `finishedAt` | DATE | yes | |

**Indexes**

- `(backupScheduleId, createdAt)` — history.
- `(teamId, type, createdAt)` — restore list and cleanup.
- Unique `(backupScheduleId)` where `type = 'backup' AND state IN ('queued','running')` — one run in progress per schedule (FR-026).
- Unique `(targetCollectionId)` where `type = 'restore' AND state IN ('queued','running')` — one restore per target (FR-048).
- Unique `(backupScheduleId, scheduledFor)` where `scheduledFor IS NOT NULL` — an occurrence is handled once.

**State**

```text
queued ──▶ running ──▶ complete
   │           └─────▶ failed
   └──────────────────▶ failed   (re-authorisation or verification refused before any write)
(skipped is terminal and created directly)
```

`BackupRun` state changes use plain updates plus a `backupRuns.update` event for the websocket. Handlers that complete or fail a run reload it first and never overwrite a terminal state.

**`BackupRestoreSummary`**

```ts
interface BackupRestoreSummary {
  updated: string[];      // document ids
  broughtBack: string[];
  created: string[];
  skipped: Array<{ title: string; reason: "elsewhere" | "url_in_use" | "invalid" }>;
  missingAttachments: Array<{ documentId: string; name: string }>;
  collectionIds: string[]; // target, or the new collections
}
```

Skipped entries carry the title from the archive and a fixed reason code only; never the id's current location.

---

## backup_archives (`BackupArchive`)

Index of objects written by backup runs. Metadata only; the archive itself lives in the customer's bucket. Source of truth for retention and for non-admin listing (research R15).

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | UUID | no | PK |
| `teamId` | UUID | no | FK `teams`, cascade |
| `backupDestinationId` | UUID | no | FK `backup_destinations`, cascade |
| `backupScheduleId` | UUID | no | FK `backup_schedules` (paranoid, so it stays resolvable) |
| `key` | STRING(1024) | no | Full object key |
| `size` | BIGINT | no | |
| `scope` | STRING | no | `workspace` or `collections`, copied from the schedule at run time |
| `collectionIds` | ARRAY(UUID) | no | Collections actually contained |
| `manifestDigest` | STRING(64) | no | SHA-256 of `backup-manifest.json`; lets restore confirm the object is the one recorded |
| `createdAt` | DATE | no | Run time |
| `removedAt` | DATE | yes | Set when retention deleted the object |

**Indexes**: unique `(backupDestinationId, key)`; `(backupScheduleId, createdAt)` where `removedAt IS NULL`; GIN on `collectionIds`.

---

## Changes to existing tables

### collections

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `lastBackupAt` | DATE | yes | Time of the last successful backup containing the collection; cleared when no live schedule covers it. Returned by `presentCollection`. |

### teams (no schema change)

New keys in the existing `preferences` JSONB, declared in `shared/types/team.ts` with defaults in the team preference defaults:

| Preference | Type | Default | Meaning |
|------------|------|---------|---------|
| `TeamPreference.BackupsEnabled` | boolean | `false` | Enable scheduled backups (FR-001) |
| `TeamPreference.CollectionManagersCanBackup` | boolean | `true` | FR-002 |
| `TeamPreference.BackupTimezone` | string (IANA) | enabling admin's zone, else `UTC` | Zone for daily and weekly times |

New server-side `TeamFlag.ScheduledBackups` for the cloud beta rollout.

### notifications (no schema change)

`NotificationData` gains optional `backupScheduleId`, `backupDestinationId`, `backupName`. New `NotificationEventType` values `backups.failed` and `backups.access_lost`.

### attachments (no schema change)

New `AttachmentPreset.BackupRestore`; keys for this preset live in their own namespace so a restore can tell the attachment was uploaded for this purpose.

### imports (no schema change)

`scratch` gains optional `attributeToCreator?: boolean`. Readers treat a missing flag as false.

---

## Shared types (`shared/types/backups.ts`)

`BackupProvider`, `BackupCredentialMode`, `BackupScope`, `BackupFrequency`, `BackupRunType`, `BackupRunState`, `BackupVerification`, `BackupRestoreMode`, `BackupStorageError`, `BackupCheckStep`, `BackupRestoreSummary`. `PlanFeature.ScheduledBackups` and `PlanFeature.HourlyBackups` are added to `shared/types/plans.ts`. `BackupValidation` (name lengths, retention range, prefix rules) is added to `shared/validations.ts`.

## Not stored

- **Signing key**: derived per use from `SECRET_KEY` and the team id (research R8).
- **Archive contents**: only in the customer's bucket, plus transient temp files and the expiring staging attachment during a restore.

## Lifecycle and cleanup

| Data | Rule | Where |
|------|------|-------|
| `backup_runs` | Deleted 90 days after `createdAt` | `CleanupOldBackupRunsTask` (daily `CronTask`) |
| `backup_archives` | Kept while the object exists; rows with `removedAt` older than 90 days are deleted | same task |
| `collections.lastBackupAt` | Outlives run history | — |
| Staging/upload attachments | `expiresAt` set at creation; deleted when the restore finishes, otherwise by `CleanupExpiredAttachmentsTask` | existing task |
| Stuck runs | `running` for more than 12 hours → `failed` | `ErrorTimedOutBackupRunsTask` (hourly) |
