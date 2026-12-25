# Data Model: Scheduled Backups

**Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All ids are UUIDs. All tables have `createdAt` and `updatedAt`. "Soft delete" means a `deletedAt` column through `ParanoidModel`. Enums live in `shared/types/backups.ts` and are stored as strings with `IsIn` validation, so adding a value needs no migration.

## Overview

```text
Team 1─1 BackupSettings
Team 1─n BackupDestination 1─n BackupSchedule n─n Collection (BackupScheduleCollection)
BackupSchedule 1─n BackupRun 1─0..1 BackupArchive
BackupArchive 0..1─n BackupRestore n─0..1 Collection (target)
Attachment (upload) 0..1─n BackupRestore
```

## backup_settings

| Column | Type | Rules |
|---|---|---|
| id | uuid PK | Equals the team id; FK teams, cascade |
| enabled | boolean | Default true |
| managersEnabled | boolean | Default true. "Collection managers can set up backups" |
| timezone | string | Default `UTC`; validated with the existing `zodTimezone` helper |

A missing row means defaults: build it in memory and insert only on update.

## backup_destinations (soft delete)

| Column | Type | Rules |
|---|---|---|
| teamId | uuid | FK teams, cascade; indexed |
| name | string | 1 to 100 characters |
| provider | enum | `aws`, `r2`, `b2`, `wasabi`, `gcs`, `minio`, `other` |
| endpoint | string | `http` or `https` origin; no credentials, path, query or fragment |
| region | string | 1 to 64 characters; default `us-east-1`, or `auto` for R2 |
| bucket | string | 3 to 63 characters, `^[A-Za-z0-9][A-Za-z0-9._-]+$` |
| prefix | string | Normalised: no leading or trailing `/`, no empty, `.` or `..` segments; up to 512 characters |
| forcePathStyle | boolean | |
| accessKeyId | blob, null | `@Encrypted`, `@SkipChangeset` |
| secretAccessKey | blob, null | `@Encrypted`, `@SkipChangeset`; never presented |
| secretChangedAt | date, null | |
| useInstanceCredentials | boolean | True only when both key fields are empty and R6 allows it |
| locationHash | string | SHA-256 of normalised endpoint, bucket and prefix |
| locationSetById | uuid | FK users; who last set endpoint, region, bucket, prefix or path style |
| confirmedAt, confirmedById | date, uuid, null | Set by an admin's confirmation or location change; cleared by a non-admin's location change |
| heldAt | date, null | Set when first found held; cleared on confirmation or when the condition ends |
| lastCheck | jsonb, null | `{ checkedAt, steps[] }`, redacted per R9 |
| createdById | uuid | FK users; shown as "Added by" |

**Rules**

- Key fields are both present or both empty.
- Keeping a saved secret requires unchanged endpoint and access key id (FR-010).
- Deleting is refused while a non-deleted schedule refers to it. The check locks the destination row; creating or re-pointing a schedule takes the same lock.
- Deleting sets both key columns to null in the same statement. The row remains so history can show its name.

## backup_schedules (soft delete)

| Column | Type | Rules |
|---|---|---|
| teamId | uuid | FK teams, cascade |
| name | string | 1 to 100 characters |
| scope | enum | `collections` or `workspace` |
| destinationId | uuid | FK backup_destinations, same team |
| folder | string | See R19 |
| frequency | enum | `hourly`, `daily`, `weekly` |
| timeOfDay | string, null | `HH:mm`; required for daily and weekly, null for hourly |
| dayOfWeek | smallint, null | 0 (Sunday) to 6; required for weekly only |
| retentionCount | integer | 1 to 365 |
| includeAttachments | boolean | Default true |
| nextRunAt | date | |
| pausedAt | date, null | |
| pausedReason | enum, null | `user` or `plan` |
| pausedById | uuid, null | |
| consecutiveFailures | integer | Default 0 |
| setterManagedCollectionIds | uuid[] | See R21; empty when the destination is confirmed |
| createdById | uuid | |

**Indexes**: `(nextRunAt)` where `deletedAt` is null; `(teamId)`; unique `(destinationId, folder)` including deleted rows.

**Rules**

- `scope = collections` requires at least one join row after every save.
- `scope` changes to `workspace` only through an explicit admin request, never from an empty list.
- Removing a collection from its last schedule does not alter `scope`.

## backup_schedule_collections

| Column | Type | Rules |
|---|---|---|
| scheduleId | uuid | FK, cascade |
| collectionId | uuid | FK collections, cascade |
| createdById | uuid | |

Unique `(scheduleId, collectionId)`; index `(collectionId)`. If cascading leaves no rows, runs fail with `no_collections`; they never widen (FR-018).

## backup_runs

| Column | Type | Rules |
|---|---|---|
| teamId, scheduleId, destinationId | uuid | |
| state | enum | `queued`, `running`, `complete`, `failed`, `skipped` |
| trigger | enum | `schedule` or `manual` |
| startedById | uuid, null | Null for scheduled runs |
| scheduledFor | date | The slot, or request time for manual runs |
| startedAt, finishedAt, heartbeatAt | date, null | |
| key | string, null | Archive path, kept after the archive is deleted |
| size | bigint, null | |
| reasonCode | enum, null | See below |
| reason | string, null | Redacted detail, up to 500 characters |
| notes | jsonb | `[{ code, collectionId? }]`; ids only (R22) |

**Indexes**: unique `(scheduleId)` where state is `queued` or `running`; `(scheduleId, scheduledFor desc)`; `(heartbeatAt)` where state is `running`.

**Reason codes**: `storage_error`, `address_not_permitted`, `too_large`, `no_collections`, `interrupted`, `schedule_deleted`, `disabled`, `destination_changed`, `internal` (failed); `paused`, `destination_held` (skipped).

**Transitions**

```text
(none) ──tick or Run now──> queued ──claimed──> running ──> complete
   │                           │                   ├──────> failed
   └──paused──> skipped        └──held──> skipped   └─held─> skipped
```

- Only `complete` triggers retention and resets `consecutiveFailures`.
- `failed` adds one to `consecutiveFailures`, except `schedule_deleted` and `disabled`. `skipped` leaves it unchanged.
- Rows are deleted 90 days after `scheduledFor`.

## backup_archives

The ledger of archives this installation wrote. It drives retention, attribution and Last backed up.

| Column | Type | Rules |
|---|---|---|
| teamId, scheduleId, destinationId | uuid | Kept when the schedule is deleted |
| runId | uuid, null | FK backup_runs, set null |
| key | string | Full object key |
| folder | string | At the time of writing |
| locationHash | string | Destination location at the time of writing |
| etag | string, null | For the pre-deletion check |
| size | bigint | |
| runAt | date | The signed time |
| scope | enum | |
| scheduleName | string | At the time of writing |
| collections | jsonb | `[{ id, name, documentCount }]` |
| collectionIds | uuid[] | GIN index |
| deletedAt | date, null | Set by retention; a plain column, not soft delete |

**Indexes**: unique `(destinationId, locationHash, key)`; `(scheduleId, runAt desc)`; GIN `(collectionIds)`.

Rows marked deleted for over 90 days are removed, except the newest row of each schedule, which Last backed up may need. Collection names here are shown only to people who currently manage the collection.

## backup_restores

| Column | Type | Rules |
|---|---|---|
| teamId, createdById | uuid | |
| source | enum | `destination` or `upload` |
| archiveId | uuid, null | Ledger row, when known |
| destinationId, key | uuid, string, null | For `destination` |
| attachmentId | uuid, null | For `upload`; set null on deletion |
| origin | enum, null | `verified`, `outside`, `other_workspace` |
| archivedAt | date, null | Signed time, or export time for outside archives |
| collections | jsonb | `[{ id, name, documentCount }]` found in the archive |
| mode | enum, null | `new_collection` or `in_place` |
| sourceCollectionId | uuid, null | Archived collection id; not a foreign key |
| targetCollectionId | uuid, null | Chosen target, or the created collection |
| confirmations | jsonb | Which warnings were accepted |
| state | enum | `preparing`, `ready`, `queued`, `running`, `complete`, `failed`, `expired` |
| progress | jsonb | `{ pagesDone, pagesTotal, attachmentsDone, attachmentsTotal }` |
| summary | jsonb, null | See below |
| reasonCode, reason | string, null | |
| startedAt, finishedAt, heartbeatAt | date, null | |

**Indexes**: unique `(targetCollectionId)` where mode is `in_place` and state is `queued` or `running`; `(teamId, createdAt desc)`.

**Summary**: `created`, `updated`, `broughtBack`, `unchanged`, `skipped` (total and by reason: `not_permitted`, `draft`, `personal`), `addressChanged`, `placedElsewhere`, `linksUnpublished`, `attachmentsReused`, `attachmentsUploaded`, `attachmentsMissing` (count and file names).

**Transitions**: `preparing` → `ready` → `queued` → `running` → `complete` or `failed`. `preparing` may go to `failed`. `ready` becomes `expired` after 24 hours. An uploaded file is deleted on reaching any final state.

## Changes to existing models

| Model | Change |
|---|---|
| `Attachment` | New preset and `restores/` key prefix; policy limits these rows to their uploader (R35) |
| `Notification` | `NotificationData` gains `backupScheduleId`, `backupDestinationId`; two new event types |
| `Team` | `TeamFlag.ScheduledBackups` |
| `PlanFeature`, `PlanHelper` | `ScheduledBackups`, `HourlyBackups` (R23) |
| `DocumentJSONExport` | Optional `stateGeneration`, written by backups only |
| `JSONExportMetadata` | `createdById` may be null for scheduled archives |
| `teamPermanentDeleter` | Destroys all seven tables, children first |

## Effects of deletion elsewhere

- **User deleted**: Schedules, destinations and history remain; the presenter shows "Deleted user".
- **Collection deleted, archived or made personal**: Left out of runs and noted.
- **Workspace permanently deleted**: All rows are removed, which erases stored secrets. Archives in the customer's bucket are left alone.
