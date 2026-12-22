# Phase 1 Data Model: Scheduled Backups

**Feature**: `001-scheduled-backups` | **Date**: 2026-12-12 | **Research**: [research.md](./research.md)

## Overview

All tables are in PostgreSQL. They are created by Sequelize migrations in `server/migrations/`, with models in `server/models/`. Every model extends `IdModel`, so ids are UUID v4 with `createdAt` and `updatedAt`. Shared enums live in `shared/types/backups.ts`.

```text
Team 1───* BackupDestination 1───* BackupSchedule *───* Collection
                 │                      │      (via BackupScheduleCollection)
                 │                      │
                 └──────────* BackupRun *┘ (scheduleId nullable; restore runs may have none)
Collection 1───* BackupRun (targetCollectionId, restores)
Attachment 1───* BackupRun (uploadAttachmentId, restores from upload)
```

## Shared enums (`shared/types/backups.ts`)

| Enum | Values |
|------|--------|
| `BackupProvider` | `aws`, `r2`, `b2`, `wasabi`, `gcs`, `minio`, `other` |
| `BackupScope` | `collections`, `workspace` |
| `BackupFrequency` | `hourly`, `daily`, `weekly` |
| `BackupRunType` | `backup`, `restore` |
| `BackupRunTrigger` | `schedule`, `manual` |
| `BackupRunState` | `pending`, `running`, `complete`, `failed`, `skipped` |
| `BackupSkipReason` | `paused`, `disabled` |
| `BackupVerification` | `verified`, `failed`, `external` |
| `BackupRestoreMode` | `new`, `inPlace` |
| `BackupCheckStep` | `write`, `list`, `read`, `delete` |
| `BackupCheckStepState` | `passed`, `failed`, `notRun` |

New values in existing enums:

- `TeamPreference.BackupsEnabled` (default `true`)
- `TeamPreference.CollectionManagersCanSetUpBackups` (default `true`)
- `PlanFeature.ScheduledBackups`
- `TeamFlag.BackupsBeta`
- `NotificationEventType.BackupFailing`

---

## BackupDestination (`backup_destinations`)

A connection to S3-compatible storage owned by the workspace (FR-001–FR-011).

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | UUID | no | PK |
| `teamId` | UUID | no | FK `teams.id` ON DELETE CASCADE |
| `createdById` | UUID | no | FK `users.id`. Used for the "person who added it" rule (FR-010). The user row is kept (users are paranoid). |
| `name` | VARCHAR(255) | no | 1–100 chars, trimmed |
| `provider` | VARCHAR(32) | no | `BackupProvider`. Informational only. |
| `endpoint` | VARCHAR(2048) | no | Absolute `http`/`https` URL, without userinfo, query or fragment (R6) |
| `region` | VARCHAR(64) | no | Default `us-east-1`; `auto` allowed |
| `bucket` | VARCHAR(255) | no | 3–63 chars, S3 bucket name charset `[a-z0-9.-]`. Some providers allow uppercase, so case-insensitive. |
| `prefix` | VARCHAR(512) | no | Default `""`. Normalized without leading or trailing `/`. Same segment rules as `folder`. |
| `forcePathStyle` | BOOLEAN | no | Default `true` |
| `accessKeyId` | VARCHAR(255) | yes | Not secret (FR-008) |
| `secretAccessKey` | BLOB | yes | `@Encrypted` (AES-256-CBC with `SECRET_KEY`). Never presented, logged or put in events. |
| `secretLastFour` | VARCHAR(4) | yes | Last 4 characters of the secret, for display |
| `lastCheckedAt` | TIMESTAMPTZ | yes | |
| `lastCheckResult` | JSONB | yes | `{ ok: boolean, steps: CheckStepResult[] }` (see contracts). Messages are already sanitized. |
| `createdAt`, `updatedAt` | TIMESTAMPTZ | no | |

**Indexes**: `(teamId)`.

**Validation rules**:

- On cloud (`env.isCloudHosted`), `accessKeyId` and `secretAccessKey` are both required (FR-005).
- Elsewhere, either both are present or both are empty.
- `accessKeyId` and `secretAccessKey` must be set together on create.
- On update, follow the R8 secret rules:
  - an omitted or empty secret keeps the stored value;
  - `null` clears it (self-hosted only);
  - a change of endpoint host requires the secret again.
- The endpoint host must not be a literal link-local or metadata address. This is checked at save time to give early feedback; the request-filtering agent enforces it at connect time (R6).
- Delete is refused while any `BackupSchedule.destinationId` references the row. The response names the schedules (FR-011). The FK is `ON DELETE RESTRICT` as a backstop.

**Derived/presented**:

- `hasSecret = secretAccessKey != null`
- `usedBy` = count of schedules using the destination, plus their names when visible

---

## BackupSchedule (`backup_schedules`)

A recurring backup job owned by the workspace (FR-012–FR-022).

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | UUID | no | PK |
| `teamId` | UUID | no | FK `teams.id` ON DELETE CASCADE |
| `createdById` | UUID | no | FK `users.id`. Used for notifications only. Runs never depend on it (FR-014). |
| `destinationId` | UUID | no | FK `backup_destinations.id` ON DELETE RESTRICT |
| `name` | VARCHAR(255) | no | 1–100 chars |
| `scope` | VARCHAR(16) | no | `BackupScope`. `workspace` is admin-only (FR-013). |
| `folder` | VARCHAR(255) | no | Default `slugify(name)`. Regex and nesting rules in R12. |
| `frequency` | VARCHAR(16) | no | `BackupFrequency`. `hourly` only when allowed (FR-021). |
| `minute` | SMALLINT | no | 0–59 |
| `hour` | SMALLINT | yes | 0–23. Required for `daily` and `weekly`, null for `hourly`. |
| `dayOfWeek` | SMALLINT | yes | 0 (Sunday)–6. Required for `weekly`, otherwise null. |
| `timezone` | VARCHAR(64) | no | IANA name, validated with `zodTimezone()`. Default: creator's timezone, else `UTC`. |
| `retention` | INTEGER | no | 1–365 (FR-012) |
| `includeAttachments` | BOOLEAN | no | Default `true` |
| `pausedAt` | TIMESTAMPTZ | yes | Non-null means paused |
| `pausedById` | UUID | yes | FK `users.id` |
| `nextRunAt` | TIMESTAMPTZ | no | Computed with `BackupScheduleHelper.nextRunAt` (R3). Recomputed on create, on timing or timezone change, and on resume. |
| `lastRunAt` | TIMESTAMPTZ | yes | Start time of the most recent run of any outcome |
| `lastSuccessAt` | TIMESTAMPTZ | yes | |
| `consecutiveFailures` | INTEGER | no | Default 0 |
| `failureNotifiedAt` | TIMESTAMPTZ | yes | Set when the 3-failure notification is sent. Cleared on success (FR-019). |
| `createdAt`, `updatedAt` | TIMESTAMPTZ | no | |

**Indexes**:

- `UNIQUE (destinationId, folder)` (FR-015)
- `(teamId)`
- `(nextRunAt) WHERE pausedAt IS NULL`, for the dispatcher. Paused schedules are still selected separately by the dispatcher so it can record `skipped` runs. That uses `(nextRunAt)` without the predicate, so both indexes are created.

**Validation rules**:

- `scope = collections` requires ≥ 1 collection at create (FR-012). Every collection id must be in the same team, not deleted, not personal (`ownerId IS NULL`), and managed by the editor (FR-035, FR-036).
- `scope = workspace` must have zero rows in `backup_schedule_collections`.
- The folder must not equal, contain, or be contained by another schedule's folder on the same destination. This is checked inside a transaction under `LockHelper.acquire("backup-destination:<id>")` (FR-015, R12).
- Changing `destinationId` or `folder`, removing a collection, or changing `scope` requires the `redirect` ability or admin rights (FR-036, FR-013).

**State transitions**:

```text
            create
              │
              ▼
         ┌─────────┐   pause    ┌────────┐
         │ active  │──────────▶│ paused │
         │(pausedAt│◀──────────│        │
         │ = null) │   resume   └────────┘
         └─────────┘ (nextRunAt recomputed from now)
              │ delete (any state; runs keep scheduleId = null)
              ▼
           deleted
```

Failure streak, kept as counters rather than a separate state:

- `consecutiveFailures` goes up by 1 on each failed run and is reset to 0 on each complete run.
- `skipped` runs do not change the streak.
- At 3 failures with `failureNotifiedAt` null, the notification is sent once.

---

## BackupScheduleCollection (`backup_schedule_collections`)

Links a collections-scope schedule to its collections.

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | UUID | no | PK |
| `scheduleId` | UUID | no | FK `backup_schedules.id` ON DELETE CASCADE |
| `collectionId` | UUID | no | FK `collections.id` ON DELETE CASCADE |
| `createdById` | UUID | no | Who added it (audit) |
| `createdAt`, `updatedAt` | TIMESTAMPTZ | no | |

**Indexes**: `UNIQUE (scheduleId, collectionId)`, `(collectionId)`.

**Lifecycle**: Collections are paranoid, so the FK cascade fires only on hard delete. On `collections.delete`, `BackupCollectionsProcessor` deletes the collection's rows, and the run also filters `deletedAt IS NULL`. Either way the collection drops out of scope (edge case "Collection deleted while in a schedule").

---

## BackupRun (`backup_runs`)

One execution of a backup or a restore (FR-018, FR-026–FR-032).

| Column | Type | Null | Notes |
|--------|------|------|-------|
| `id` | UUID | no | PK. Also the Bull `jobId`. |
| `teamId` | UUID | no | FK `teams.id` ON DELETE CASCADE |
| `type` | VARCHAR(16) | no | `BackupRunType` |
| `trigger` | VARCHAR(16) | no | `BackupRunTrigger`. Restores are always `manual`. |
| `scheduleId` | UUID | yes | FK `backup_schedules.id` ON DELETE SET NULL |
| `scheduleName` | VARCHAR(255) | yes | Copy of the name, kept for history after the schedule is deleted |
| `destinationId` | UUID | yes | FK `backup_destinations.id` ON DELETE SET NULL |
| `createdById` | UUID | yes | Who started it. Null for scheduled runs (FR-018). |
| `state` | VARCHAR(16) | no | `BackupRunState` |
| `skipReason` | VARCHAR(16) | yes | `BackupSkipReason`, when `state = skipped` |
| `scheduledFor` | TIMESTAMPTZ | yes | The due time this run belongs to (scheduled runs) |
| `archiveKey` | VARCHAR(2048) | yes | Full object key `<prefix>/<folder>/<YYYYMMDDTHHMMSSZ>.zip` (FR-024), or the source key for restores |
| `size` | BIGINT | yes | Archive size in bytes |
| `collectionIds` | UUID[] | yes | Collections included (backup) or touched (restore). Replaced on update, never mutated in place. |
| `error` | TEXT | yes | Sanitized and truncated provider or validation message (R8) |
| `warning` | TEXT | yes | For example, a retention deletion failure |
| `verification` | VARCHAR(16) | yes | `BackupVerification` (restore) |
| `restoreMode` | VARCHAR(16) | yes | `BackupRestoreMode` |
| `sourceCollectionId` | UUID | yes | Collection id inside the archive (restore). No FK. |
| `targetCollectionId` | UUID | yes | FK `collections.id` ON DELETE SET NULL (restore in place) |
| `uploadAttachmentId` | UUID | yes | FK `attachments.id` ON DELETE SET NULL (restore from upload) |
| `importId` | UUID | yes | FK `imports.id` ON DELETE SET NULL (restore as new) |
| `progress` | JSONB | yes | `{ pages: number, attachments: number, totalPages?: number }` |
| `summary` | JSONB | yes | See contracts `RestoreSummary` |
| `startedAt` | TIMESTAMPTZ | yes | |
| `completedAt` | TIMESTAMPTZ | yes | `duration = completedAt - startedAt` |
| `createdAt`, `updatedAt` | TIMESTAMPTZ | no | |

**Indexes**:

- `(teamId, createdAt DESC)` (history)
- `(scheduleId, createdAt DESC)`
- `UNIQUE (scheduleId, scheduledFor) WHERE scheduledFor IS NOT NULL` (dispatcher idempotency, R2)
- `UNIQUE (scheduleId) WHERE type = 'backup' AND state IN ('pending','running')` (one run at a time, FR-016)
- `UNIQUE (targetCollectionId) WHERE type = 'restore' AND state IN ('pending','running')` (one restore per collection, FR-032)
- `(createdAt)` (90-day cleanup)

**State transitions**:

```text
backup:  pending ──▶ running ──▶ complete
                        └──────▶ failed
         (created directly as) skipped   [paused / disabled at due time]

restore: pending ──▶ running ──▶ complete   (summary filled)
                        └──────▶ failed     (verification failure: nothing written)
```

- `running` runs older than 24 h are set to `failed` ("Timed out") by `CleanupBackupRunsTask`.
- Runs older than 90 days are deleted by the same task (FR-018).
- A `complete` backup run triggers retention (FR-017), updates `collections.lastBackedUpAt` (FR-022), and resets the schedule's failure streak.
- A `failed` run never triggers retention.

---

## Changes to existing tables

| Table | Change | Purpose |
|-------|--------|---------|
| `collections` | `lastBackedUpAt TIMESTAMPTZ NULL` | "Last backed up" on Overview (FR-022, R16). Set by successful runs and cleared when no unpaused schedule covers the collection. |
| `teams.preferences` (JSONB) | new keys `backupsEnabled`, `collectionManagersCanSetUpBackups` | FR-033 toggles |
| `teams.flags` (JSONB) | new key `backupsBeta` | Cloud beta flag (FR-041) |

No change to `documents`, `attachments` or `revisions`. In-place restore writes existing columns, including explicit `id` and `urlId` on create.

---

## Non-persisted structures

### Archive (zip in a destination)

Format is in [contracts/archive-format.md](./contracts/archive-format.md).

- Object key: `<prefix>/<folder>/<YYYYMMDDTHHMMSSZ>.zip`
- Contents:
  - `<Collection name>.json` (one per collection, the existing `CollectionJSONExport` type)
  - `metadata.json`
  - attachment files at their storage keys
  - `.outline-backup/manifest.json`
  - `.outline-backup/manifest.sig`

### Backup signing key

`HKDF-SHA256(ikm = SECRET_KEY bytes, salt = teamId, info = "outline:backup-signing:v1", L = 32)`. It is derived on demand and never stored (FR-025, R5).

### Check connection result

`{ ok, steps: [{ step: BackupCheckStep, state: BackupCheckStepState, durationMs, status?: number, message?: string }] }`. The message is plain text, at most 1,000 characters, and redacted (FR-003, R8).

## Requirement traceability

| Entity / field | Requirements |
|----------------|--------------|
| BackupDestination (all) | FR-001, FR-002, FR-005, FR-007, FR-008, FR-009, FR-010, FR-011 |
| BackupDestination.lastCheckResult | FR-003, FR-004, SC-008 |
| BackupSchedule.scope + BackupScheduleCollection | FR-012, FR-013, FR-014, FR-035, FR-036 |
| BackupSchedule.folder | FR-015, FR-017, FR-024 |
| BackupSchedule.frequency/minute/hour/dayOfWeek/timezone/nextRunAt | FR-012, FR-016, FR-021 |
| BackupSchedule.consecutiveFailures/failureNotifiedAt | FR-019 |
| BackupRun | FR-016, FR-018, FR-020, FR-026–FR-032 |
| collections.lastBackedUpAt | FR-022 |
| team preferences / flags | FR-033, FR-034, FR-041 |
