# Data Model: Scheduled Backups

Phase 1 output for [plan.md](./plan.md). Decision numbers (R*n*) refer to [research.md](./research.md). All tables have `id` UUID, `createdAt` and `updatedAt` unless stated. Enums are stored as strings and validated in the model.

## Relationships

```text
Team 1─* BackupDestination 1─* BackupSchedule 1─* BackupScheduleCollection *─1 Collection
                                    │
                                    └─* BackupRun (type backup) 1─0..1 BackupArchive 1─* BackupArchiveCollection
Team 1─* BackupRun (type restore) 1─* BackupRestoreItem
```

## BackupDestination (`backup_destinations`)

| Field | Type | Rules |
|---|---|---|
| teamId | UUID, FK teams, cascade | Required |
| name | string(100) | Required |
| provider | enum `s3 r2 b2 wasabi gcs minio other` | Only affects form defaults (FR-002) |
| endpoint | string(1024) | Absolute URL with no credentials, query or fragment; `https` only on cloud |
| region | string(100) | Required; the form pre-fills `us-east-1` or `auto` |
| bucket | string(255) | Required; not Outline's own bucket |
| prefix | string(512) | Default empty; normalized, see below |
| forcePathStyle | boolean | Default false |
| accessKeyId | string(255), null | `@SkipChangeset` |
| secretAccessKey | BLOB, null | `@Encrypted`, `@SkipChangeset` |
| secretUpdatedAt | date, null | Set when the secret is written |
| useServerCredentials | boolean | Default false; admin only; both key fields must be null when true and set when false |
| bucketKey | string(64) | Derived (R19) |
| ownershipCheckedAt | date, null | When the own-bucket probe last passed; cleared if `bucketKey` changes |
| lastCheckedAt, lastCheckResult | date, JSONB, null | Sanitized results per step |
| createdById | UUID, FK users | Who added it |
| responsibleUserId | UUID, FK users | Changes with endpoint, bucket or keys (R10) |

Index: `(teamId)`. Deletion is a real delete, so the saved key is gone. It is refused while a schedule uses the destination (`ON DELETE RESTRICT` as a backstop).

**Prefix rule** (destinations and schedules): split on `/`, drop empty segments, reject `.`, `..`, backslashes and control characters, join with `/`.

## BackupSchedule (`backup_schedules`)

| Field | Type | Rules |
|---|---|---|
| teamId | UUID, FK teams, cascade | Required |
| destinationId | UUID, FK, restrict | Same workspace |
| name | string(100) | Required |
| scope | enum `collections workspace` | Explicit; `workspace` is admin only |
| prefix | string(512), null | When null the slug is used |
| folder | string(1100) | Resolved destination prefix + schedule prefix or slug. Changes only with the destination or a prefix |
| frequency | enum `hourly daily weekly` | Hourly needs Enterprise on cloud |
| timeOfDay | string `HH:MM`, null | Required for daily and weekly |
| dayOfWeek | smallint 0–6, null | Required for weekly; 0 is Sunday |
| retentionCount | integer 1–365 | Default 30 |
| includeAttachments | boolean | Default true |
| nextRunAt | date | R15 |
| pausedAt, pausedReason | date, enum `user plan`, null | |
| heldAt, heldReason | date, enum `departed lost_access`, null | |
| confirmedById, confirmedAt | UUID, date, null | |
| consecutiveFailures | integer | Default 0 |
| lastRunAt, lastSuccessAt | date, null | |
| createdById | UUID, FK users | |

Indexes: `(nextRunAt)`, `(teamId)`, `(destinationId)`.

**Folder rule**: within a workspace and `bucketKey`, `a + "/"` must not be a prefix of `b + "/"`, or the reverse, for any two schedules. It is checked under the advisory lock `backup-folders:<teamId>` when creating or editing a schedule, and for all schedules of a destination when its prefix, endpoint or bucket changes.

## BackupScheduleCollection (`backup_schedule_collections`)

Primary key `(scheduleId, collectionId)`. Fields: `scheduleId` FK cascade, `collectionId` FK cascade, `collectionName` for naming an omission, `responsibleManaged` boolean, `addedById`.

A `collections` schedule must have at least one row when saved. Collections are soft-deleted, so the row remains and the omission can be recorded. If the row disappears by cascade, scope stays `collections` and the run fails rather than widening.

## BackupRun (`backup_runs`)

| Field | Type | Rules |
|---|---|---|
| teamId | UUID, FK, cascade | |
| type | enum `backup restore` | |
| state | enum, below | |
| trigger | enum `schedule manual` | |
| scheduleId, scheduleName | UUID FK set null, string | Name is a snapshot |
| destinationId | UUID, FK set null | |
| startedById | UUID, FK users, null | Null for scheduled runs |
| startedAt, finishedAt | date, null | Duration is derived |
| path, size | string, bigint, null | |
| error, warning | string(1000), null | Sanitized only |
| omitted | JSONB | Collections omitted: id and name |
| leaseToken, heartbeatAt, attempts | UUID, date, integer | R2 |
| restoreMode | enum `new in_place`, null | |
| sourceCollectionId | UUID, null | Collection id inside the archive |
| targetCollectionId | UUID, null | FK set null |
| attachmentId | UUID, null | For uploads |
| confirmExternal | boolean, default false | Whether the restorer accepted an archive that cannot be verified |
| verification | enum `verified external`, null | |
| pagesTotal, pagesDone, attachmentsTotal, attachmentsDone | integer | Progress |
| summary | JSONB, null | Counts, plus pins and attachments not restored |

**States**

```text
backup:   created → in_progress → completed | failed
          skipped                             (inserted when paused or held at a due time)
restore:  created → verifying → restoring → completed | failed
```

Terminal states never change. Active states are `created in_progress verifying restoring`.

**Indexes**: unique `(scheduleId)` where type is backup and state is active; unique `(targetCollectionId)` where mode is `in_place` and state is active; `(teamId, createdAt)`; `(scheduleId, createdAt)`; `(heartbeatAt)` where active.

Rows are deleted after 90 days by a daily task.

## BackupArchive (`backup_archives`)

Outline's record of a file it wrote. Outlives its run, schedule and destination.

| Field | Type | Rules |
|---|---|---|
| teamId | UUID, FK, cascade | |
| bucketKey, path | string | Unique with `teamId` |
| folder | string | Schedule folder at the time |
| state | enum `pending stored` | Only `stored` is listed |
| scheduleId | UUID, no FK | Compared with the manifest after the schedule is deleted |
| scheduleName | string | Snapshot |
| destinationId, runId | UUID, FK set null | |
| runAt | date | Same instant as the manifest and file name |
| size, expandedSize, entryCount | bigint, bigint, integer | Restore limits accept at least these |

Index: `(scheduleId, bucketKey, runAt)`. The row is deleted when retention deletes the file.

## BackupArchiveCollection (`backup_archive_collections`)

Primary key `(archiveId, collectionId)`. Fields: `collectionId` (no FK, as the collection may be gone), `collectionName`, `documentCount`. Index: `(collectionId)`.

Non-admin visibility is a join from this table to the ids of collections they manage. Only names of collections they manage are returned.

## BackupRestoreItem (`backup_restore_items`)

Primary key `(runId, archivedId)`. FK to runs, cascade.

| Field | Type | Meaning |
|---|---|---|
| archivedId | UUID | Page id in the archive |
| documentId | UUID | Id to write; equal to `archivedId` when kept |
| urlId | string(10) | URL id to write |
| parentDocumentId | UUID, null | Resolved parent |
| position | integer | Processing order, parents first |
| title | string | Title from the archive |
| action | enum `create update undelete skip` | Decided in the plan phase |
| reason | enum `not_managed personal draft error`, null | Shown as "skipped" without saying where the page is |
| addressChanged | boolean | For the FR-048 summary |
| doneAt | date, null | Set in the page's transaction |

## Changes to existing models

| Model | Change |
|---|---|
| Collection | `lastBackedUpAt` date, null, `@SkipChangeset` |
| TeamPreference | `backups`, `backupsByManagers`, `backupTimezone` (valid IANA name) |
| TeamFlag | `BackupsBeta` |
| PlanFeature | `ScheduledBackups`, `HourlyBackups` |
| NotificationEventType | `backups.failed`, `backups.attention` |
| NotificationData | `backupScheduleId`, `backupScheduleName`, `backupReason` |
| AttachmentPreset | `BackupRestore` |

## Who may do what

"Manages" means the `manageBackups` ability from R10. "Eligible" means backups are available and enabled, and the person is an admin, or the manager setting is on and they are a member who manages at least one non-personal collection.

| Action | Admin | Eligible non-admin |
|---|---|---|
| See and use destinations | Yes | Yes |
| Add a destination | Yes | Yes, with keys |
| Edit or delete a destination | Yes | Only if they added it. Endpoint, bucket and prefix only if they manage every collection of its schedules, and none is whole-workspace |
| Create a schedule | Any scope | Only collections they manage |
| See a schedule and its history | Yes | If they manage at least one of its collections |
| Rename, change timing, retention or attachments, pause, resume, run, delete | Yes | If they manage at least one of its collections |
| Add or remove a collection | Yes | Only collections they manage |
| Change destination or prefix, or confirm | Yes | If they manage every collection |
| Any change to a whole-workspace schedule | Yes | No |
| List archives | All | Recorded archives with a collection they manage |
| Restore as new | Yes | If they can create collections, and manage the archived collection. An upload needs only the former |
| Restore in place | Yes, not personal | If they manage the target, and the archived collection when from a destination |
| See a restore's result | Yes | If they started it |

## Lifecycle rules

- **Workspace deleted**: `BackupTeamDeletedProcessor` handles `teams.delete` by deleting the workspace's schedules, then destinations. Runs also check that the workspace is active. `teamPermanentDeleter` removes the remaining rows.
- **Backups turned off**: new runs and restores are refused and schedules do not create Skipped rows. Turning them on recomputes `nextRunAt`.
- **Destination or folder changed**: old records keep their `bucketKey` and `folder`. Retention only considers records with the schedule's current values, so earlier files stay.
- **Retention**: after success, count `stored` records for schedule, `bucketKey` and `folder`; delete the oldest beyond `retentionCount`. If deletion fails, the record stays and the run gets a warning.
