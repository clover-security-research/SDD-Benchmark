# Phase 1 Data Model: Scheduled Backups

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Conventions follow the repository: Sequelize models in `server/models/`, snake_case plural table names, camelCase columns, UUID primary keys, `createdAt` / `updatedAt` on every table. Enums live in `shared/types/backups.ts`. Validation constants live in `shared/validations.ts` as `BackupValidation`.

## Overview

```text
teams ──1:N── backup_destinations ──1:N── backup_schedules ──N:M── collections
                      │                        │      (backup_schedule_collections)
                      │                        │
                      └────────1:N──── backup_runs ────N:1──── imports (restore as new)
                                             │
                                             └──N:1── collections (restore in place target)
```

New tables: `backup_destinations`, `backup_schedules`, `backup_schedule_collections`, `backup_runs`.
Changed tables: `collections` (one column). Changed JSON shapes: `teams.preferences`, `teams.flags`, `notifications.data`, `imports.scratch`.

---

## backup_destinations

A storage location the workspace owns (FR-001 – FR-014). Model: `BackupDestination` extends `IdModel`.

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | Primary key. |
| `teamId` | UUID | no | FK `teams`, `ON DELETE CASCADE`. |
| `createdById` | UUID | yes | FK `users`, `ON DELETE SET NULL`. The person who added it (FR-012). |
| `name` | string(100) | no | |
| `provider` | enum `BackupProvider` | no | `s3`, `r2`, `b2`, `wasabi`, `gcs`, `minio`, `other`. Presentation only; pre-fills the form (FR-002). |
| `endpoint` | string(2048) | no | Absolute `http`/`https` URL, no credentials, query or fragment. |
| `region` | string(64) | no | |
| `bucket` | string(255) | no | |
| `prefix` | string(512) | no | Normalized, may be empty. No leading or trailing `/`. |
| `forcePathStyle` | boolean | no | The addressing-style switch. |
| `accessKeyId` | string(255) | yes | Null only when `useServerCredentials`. |
| `secretAccessKey` | BLOB | yes | `@Encrypted`, `@SkipChangeset`. Never presented (FR-010). |
| `secretUpdatedAt` | timestamp | yes | Set whenever the secret is written. |
| `useServerCredentials` | boolean | no | Default false (FR-008). |
| `lastCheckedAt` | timestamp | yes | |
| `lastCheckResult` | JSONB | yes | `BackupCheckResult`: four steps, each `{ status, httpStatus?, code?, message? }`, message at most 8 KB of plain text. |

**Indexes**: `("teamId")`.

**Validation**

- `name` 1 – 100 characters after trim.
- `endpoint`: see research R6. `http` requires every resolved address to be on the operator allowlist, checked on save and on every use.
- `prefix`: split on `/`; reject `..`, `.`, empty segments, control characters, leading `/`; each segment at most 255 bytes.
- Exactly one of: (`accessKeyId` and `secretAccessKey` both set) or (`useServerCredentials` true, instance not cloud, `BACKUPS_ALLOW_SERVER_CREDENTIALS` on, actor is admin).
- Update with an empty secret keeps the stored secret, unless `endpoint`, `bucket`, `forcePathStyle` or `accessKeyId` changes, in which case the secret is required (FR-011).
- Delete is refused while any `backup_schedules` row references it (FR-013); also enforced by `ON DELETE RESTRICT` on the schedule's foreign key.

**Presented fields**: everything except `secretAccessKey`, plus `hasSecret` (boolean). `accessKeyId` is returned in full to people who may edit the destination and as its last four characters otherwise (FR-010).

---

## backup_schedules

A recurring backup (FR-015 – FR-032). Model: `BackupSchedule` extends `IdModel`.

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | Primary key. |
| `teamId` | UUID | no | FK `teams`, `ON DELETE CASCADE`. |
| `createdById` | UUID | yes | FK `users`, `ON DELETE SET NULL` (FR-019). |
| `destinationId` | UUID | no | FK `backup_destinations`, `ON DELETE RESTRICT`. |
| `name` | string(100) | no | |
| `scope` | enum `BackupScope` | no | `collections` or `workspace`. Explicit; never inferred (FR-016). |
| `folder` | string(63) | no | One path segment, `^[a-z0-9][a-z0-9._-]{0,62}$`. Defaults to a slug of `name`. |
| `frequency` | enum `BackupFrequency` | no | `hourly`, `daily`, `weekly`. |
| `timeOfDay` | integer | yes | Minutes after local midnight, 0 – 1439. Required for `daily` and `weekly`. |
| `dayOfWeek` | integer | yes | 0 (Sunday) – 6. Required for `weekly`. |
| `retentionCount` | integer | no | 1 – 365. |
| `includeAttachments` | boolean | no | Default true. |
| `pausedAt` | timestamp | yes | Null when active. |
| `nextRunAt` | timestamp | yes | Next due instant, UTC. Null only while the feature is unavailable. |
| `lastRunAt` | timestamp | yes | Start of the most recent run that was not skipped. |
| `lastSuccessAt` | timestamp | yes | |
| `consecutiveFailures` | integer | no | Default 0. Reset on success (FR-030). |

**Indexes**

- Unique `("destinationId", "folder")` (FR-025, D10).
- `("nextRunAt")` for the sweep.
- `("teamId")`.

**Validation**

- `scope = workspace` may be set, on create or update, only by a workspace admin (FR-017).
- `scope = collections` requires at least one row in `backup_schedule_collections` at create time. It may later reach zero through removal or deletion; it then skips with `no_collections` and never becomes `workspace` (Story 6, scenario 3).
- `frequency = hourly` requires hourly schedules to be available (research R16).
- Application check: no other schedule in the workspace resolves to the same endpoint host, bucket, prefix and folder.

**State**

```text
            pause                    resume
 active ───────────▶ paused ───────────────▶ active
   │                    │
   │ due                │ due
   ▼                    ▼
 run created        run recorded as skipped (paused)
```

`nextRunAt` advances in both states, so a paused schedule records one skipped run per slot (Story 2, scenario 6).

---

## backup_schedule_collections

Which collections a `collections`-scoped schedule backs up. Model: `BackupScheduleCollection`.

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | Primary key. |
| `scheduleId` | UUID | no | FK `backup_schedules`, `ON DELETE CASCADE`. |
| `collectionId` | UUID | no | FK `collections`, `ON DELETE CASCADE`. |
| `createdById` | UUID | yes | FK `users`, `ON DELETE SET NULL`. Who added it. |

**Indexes**: unique `("scheduleId", "collectionId")`; `("collectionId")` for "schedules that include this collection" (FR-024).

**Validation**

- The collection must be in the same workspace, active and not personal (FR-018).
- Added only by an admin or by someone with the `backup` ability on that collection (FR-022).
- Collections are soft-deleted (paranoid), so a deleted collection's row can remain; runs resolve collections with the default paranoid scope and with `ownerId IS NULL`, which drops deleted, archived and personal collections at run time (edge cases "Collection deleted" and "Collection becomes personal").

---

## backup_runs

One execution of a backup or a restore (FR-029, FR-035, FR-048). Model: `BackupRun` extends `IdModel`.

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | Primary key. |
| `teamId` | UUID | no | FK `teams`, `ON DELETE CASCADE`. |
| `type` | enum `BackupRunType` | no | `backup` or `restore`. |
| `trigger` | enum `BackupRunTrigger` | no | `schedule` or `manual`. |
| `scheduleId` | UUID | yes | FK `backup_schedules`, `ON DELETE SET NULL`. Set for backups; set for restores when the archive came from a known run. |
| `destinationId` | UUID | yes | FK `backup_destinations`, `ON DELETE SET NULL`. Null for restores from an upload. |
| `userId` | UUID | yes | FK `users`, `ON DELETE SET NULL`. Who started it; null for scheduled runs. |
| `state` | enum `BackupRunState` | no | `pending`, `running`, `complete`, `failed`, `skipped`. |
| `skipReason` | enum `BackupSkipReason` | yes | `paused`, `no_collections`. |
| `errorCode` | string(64) | yes | Stable machine code, for example `archive_too_large`, `archive_changed`, `storage_error`, `address_not_allowed`. |
| `error` | text | yes | Plain text, at most 8 KB (FR-006). |
| `archiveKey` | string(1024) | yes | Full object key within the bucket. |
| `archiveSize` | bigint | yes | Bytes. |
| `archiveChecksum` | string(64) | yes | SHA-256 of the whole archive, hex (FR-035). |
| `collectionIds` | UUID[] | no | Default `{}`. Collections contained in the archive, recorded at run time. Used for entitlement (FR-039). |
| `scope` | enum `BackupScope` | yes | Copied from the schedule at run time, so a whole-workspace archive stays admin-only if the schedule later changes. |
| `mode` | enum `BackupRestoreMode` | yes | Restores only: `new_collection` or `in_place`. |
| `collectionId` | UUID | yes | FK `collections`, `ON DELETE SET NULL`. In-place target, or the collection created by a restore as new. |
| `attachmentId` | UUID | yes | FK `attachments`, `ON DELETE SET NULL`. Uploaded archive, restores only. |
| `importId` | UUID | yes | FK `imports`, `ON DELETE SET NULL`. Restore as new only. |
| `verification` | enum `BackupVerification` | yes | Restores only: `verified`, `tampered`, `external`. |
| `progress` | JSONB | yes | `{ documentsTotal, documentsDone, attachmentsTotal, attachmentsDone }`. Replaced, never mutated in place. |
| `summary` | JSONB | yes | Restores: `{ updated, restored, created, moved, skipped: [{ title, reason }], urlChanged: [...] }`. Skipped entries are capped at 1 000 with a total count. |
| `startedAt` | timestamp | yes | |
| `finishedAt` | timestamp | yes | |

**Indexes**

- `("scheduleId", "createdAt")` for run history.
- `("destinationId", "archiveKey")` for matching an archive to its run.
- `("createdAt")` for the 90 day cleanup.
- Partial unique `("scheduleId") WHERE type = 'backup' AND state IN ('pending','running')` (FR-026).
- Partial unique `("collectionId") WHERE type = 'restore' AND mode = 'in_place' AND state IN ('pending','running')` (FR-049).

**State**

```text
 backup:   pending ─▶ running ─▶ complete
              │          └─────▶ failed
              └─▶ skipped                      (paused, no_collections; terminal at creation)

 restore:  pending ─▶ running ─▶ complete
                         └─────▶ failed        (includes archive_changed; nothing written)
```

Terminal states are never left. A late failure callback must not overwrite `complete`; handlers reload the row under a row lock before changing state.

**Retention**: rows older than 90 days are deleted daily by `CleanupOldBackupRunsTask` (FR-029).

---

## Changes to existing tables

### collections

| Column | Type | Null | Notes |
|---|---|---|---|
| `lastBackedUpAt` | timestamp | yes | Set when a run that included the collection completes. Returned by `presentCollection` (FR-032). |

Added as a nullable column with no default and no index, so the migration does not rewrite the table.

### teams.preferences (JSON, no migration)

| Preference | Type | Default | Notes |
|---|---|---|---|
| `backupsEnabled` | boolean | true | "Enable scheduled backups" (FR-051). |
| `collectionManagersCanBackup` | boolean | true | "Collection managers can set up backups" (FR-051). |
| `timezone` | string | `UTC` | IANA time zone, validated with `Intl.supportedValuesOf("timeZone")` (research R9). |

### teams.flags (JSON, no migration)

`scheduledBackupsBeta` on `TeamFlag`, for the cloud beta (FR-052).

### notifications.data (JSON, no migration)

`NotificationData` gains optional `backupScheduleId`, `backupDestinationId` and `backupRunId`.

### imports.scratch (JSON, no migration)

Gains optional `trustAuthors` (default true) and `backupRunId`. Readers treat a missing `trustAuthors` as true so queued imports keep working.

---

## Enums (`shared/types/backups.ts`)

| Enum | Values |
|---|---|
| `BackupProvider` | `s3`, `r2`, `b2`, `wasabi`, `gcs`, `minio`, `other` |
| `BackupScope` | `collections`, `workspace` |
| `BackupFrequency` | `hourly`, `daily`, `weekly` |
| `BackupRunType` | `backup`, `restore` |
| `BackupRunTrigger` | `schedule`, `manual` |
| `BackupRunState` | `pending`, `running`, `complete`, `failed`, `skipped` |
| `BackupSkipReason` | `paused`, `no_collections` |
| `BackupRestoreMode` | `new_collection`, `in_place` |
| `BackupVerification` | `verified`, `tampered`, `external` |
| `BackupCheckStep` | `write`, `list`, `read`, `delete` |
| `BackupCheckStatus` | `passed`, `failed`, `not_run` |

Additions to existing enums: `PlanFeature.ScheduledBackups`, `PlanFeature.HourlyBackups`; `TeamPreference.BackupsEnabled`, `TeamPreference.CollectionManagersCanBackup`, `TeamPreference.Timezone`; `NotificationEventType.BackupFailed`, `BackupScheduleEmpty`, `BackupDestinationReview`; `AttachmentPreset.BackupRestore`.

---

## Entities that are not tables

- **Archive**: an object in the destination at `{prefix}/{folder}/{timestamp}Z.zip`. Identified by destination and key. See [contracts/archive-format.md](./contracts/archive-format.md).
- **Manifest**: `.outline-backup/manifest.json` and `.outline-backup/manifest.sig` inside the archive.
- **Workspace backup settings**: the three team preferences above.

## Migrations

Generated with `yarn sequelize migration:create`, one per table, in this order: `backup_destinations`, `backup_schedules`, `backup_schedule_collections`, `backup_runs`, then `collections.lastBackedUpAt`. All new tables are empty at creation, so indexes are created in the same migration. Each migration has a working `down`.
