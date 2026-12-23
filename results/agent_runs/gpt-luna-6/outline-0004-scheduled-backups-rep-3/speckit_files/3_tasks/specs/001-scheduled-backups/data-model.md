# Data Model: Scheduled Backups

## Entities

### BackupDestination

One customer-owned object storage destination within a workspace.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | UUID | Primary key. |
| `teamId` | UUID | Required workspace owner; indexed. |
| `createdById` | UUID, nullable | Original creator; nullable so destination survives user removal. |
| `name` | string | Required, workspace-unique or validated as unique by command. |
| `provider` | enum/string | S3, R2, B2, Wasabi, GCS interoperability, MinIO, or compatible endpoint. |
| `endpoint` | URL | Required; allow configured HTTP for private-network storage. |
| `region` | string | Required SDK region/configuration value. |
| `bucket` | string | Required. |
| `prefix` | string, nullable | Optional base path, normalized to path segments. |
| `forcePathStyle` | boolean | Controls S3 request addressing. |
| `accessKeyId` | encrypted string, nullable | Optional; omitted credentials use the configured SDK provider chain. Excluded from change records. |
| `secretAccessKey` | encrypted string, nullable | Optional; empty edits retain the stored value. Excluded from change records. |
| `lastCheckAt` | timestamp, nullable | Last completed connection check. |
| `lastCheckResult` | JSON, nullable | Per-step status and safe provider response details. |
| timestamps | timestamps | Standard Sequelize timestamps and soft-delete behavior as appropriate. |

**Relationships**: Belongs to Team; has many BackupSchedules. Deletion is rejected while any active schedule references it.

**Validation**: A check uses a unique temporary object under the destination's configured prefix. Its result captures write/list/read/delete outcomes. Saved interactive responses mask credential values, including only their suffix; authorized infrastructure configuration retrieval may return the saved value. Secret values never enter logs, presenters used for ordinary lists, or Events.

### BackupSchedule

A durable workspace-owned rule that determines what to archive and when.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | UUID | Primary key. |
| `teamId` | UUID | Required workspace owner; indexed. |
| `destinationId` | UUID | Required destination in the same workspace; deletion restricted while referenced. |
| `createdById` | UUID, nullable | Historical creator only; no operational dependency. |
| `name` | string | Required. |
| `prefix` | string, nullable | Optional schedule-specific path below destination prefix. |
| `isWorkspaceWide` | boolean | Admin-only scope; includes private collections and excludes personal collections. |
| `frequency` | enum | `hourly`, `daily`, or `weekly`. |
| `timeOfDay` | string, nullable | Local `HH:mm`; required for daily/weekly, ignored for hourly. |
| `weekday` | integer, nullable | 0–6; required for weekly only. |
| `timeZone` | IANA timezone string | Required schedule timezone snapshot sourced from the Team preference. |
| `nextRunAt` | timestamp | Required due time in UTC, atomically advanced when claimed/recomputed. |
| `retentionCount` | integer | 1–365. |
| `includeAttachments` | boolean | Defaults to true. |
| `pausedAt` | timestamp, nullable | Non-null prevents dispatcher starts. |
| `consecutiveFailures` | integer | Non-negative; resets on success. |
| timestamps | timestamps | Standard timestamps. |

**Relationships**: Belongs to Team and BackupDestination; belongs to many Collections through `BackupScheduleCollection`; has many BackupRuns. Creator is informational and does not determine continued operation.

**Validation**: Whole-workspace schedules require an admin and have no explicit collection rows. Collection schedules require at least one active, same-team collection the creator may manage; personal collections are prohibited. A manager may edit only a collection scope they currently manage, and the resulting membership is validated before saving.

### BackupScheduleCollection

Join row for a schedule with explicit collection scope.

| Field | Type | Rules |
| --- | --- | --- |
| `scheduleId` | UUID | Part of primary key; required. |
| `collectionId` | UUID | Part of primary key; required and indexed. |
| timestamps | timestamps | Standard timestamps if required by the existing join model convention. |

**Validation**: Both sides must belong to the same Team; collection must not be personal. A scope must not mix a workspace-wide flag with explicit collection rows.

### BackupRun

Durable history and progress row for one backup or restore operation.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | UUID | Primary key. |
| `teamId` | UUID | Required workspace owner; indexed. |
| `scheduleId` | UUID, nullable | Set for scheduled/manual backup runs; null for independent restore uploads. |
| `destinationId` | UUID, nullable | Destination used for backup or archive browse/restore. |
| `kind` | enum | `backup` or `restore`. |
| `state` | enum | `queued`, `running`, `complete`, `error`, or `cancelled`. |
| `requestedById` | UUID, nullable | Actor who requested a manual run/restore; nullable for automatic run. |
| `startedAt`, `completedAt` | timestamps, nullable | Lifecycle times; `durationMs` is computed/stored on completion. |
| `archiveKey` | string, nullable | Destination object key; never a public URL. |
| `archiveSize` | bigint, nullable | Bytes, checked against instance maximum. |
| `manifestState` | enum/string, nullable | `verified`, `unsigned`, or `not_applicable`; mismatch ends restore as error. |
| `targetCollectionId` | UUID, nullable | Restore target; `null` when restoring as a new collection. |
| `resultCollectionId` | UUID, nullable | Result collection for restore completion. |
| `restoreMode` | enum/string, nullable | `new_collection` or `in_place`. |
| `pagesCompleted`, `pagesTotal` | integer | Non-negative progress counters. |
| `attachmentsCompleted`, `attachmentsTotal` | integer | Non-negative progress counters. |
| `errorCode` | string, nullable | Safe internal outcome category. |
| `errorMessage` | text, nullable | Human-readable provider or validation error; redact credentials. |
| `providerStatus` | integer, nullable | Storage service response status where available. |
| `providerResponse` | text, nullable | Capped provider response body, retained for authorized history. |
| timestamps | timestamps | Standard timestamps. |

**Relationships**: Belongs to Team; optionally belongs to schedule, destination, requesting user, target collection, and result collection.

**Constraints and state transitions**:

```text
queued -> running -> complete
                  -> error
                  -> cancelled
```

- A partial unique PostgreSQL index allows at most one `queued` or `running` backup-kind run per non-null schedule.
- Scheduled work uses a transaction to create the run and claim/advance the schedule before enqueueing. Enqueue errors are recorded/retried without losing the durable row.
- A second run-now request returns the active run with `ignored: true` and does not enqueue work.
- 90-day cleanup removes database history; destination objects are not deleted by history cleanup.
- Failed backups never trigger archive retention cleanup.

### Archive manifest

Stored as `manifest.json` inside each Scheduled Backups archive (not a relational row).

| Field | Type | Rules |
| --- | --- | --- |
| `format` | string | Stable manifest format name and version. |
| `teamId`, `runId` | UUID | Workspace and BackupRun identifiers. |
| `createdAt` | ISO timestamp | Archive generation time. |
| `files` | array | Relative archive path, byte length, and SHA-256 hash for every payload file except the manifest/signature itself. |
| `signature` | object | HMAC-SHA-256 plus key-version identifier over canonical manifest content without the signature field. |

Archives with no manifest are labeled unsigned legacy archives and remain eligible for restore. A present invalid manifest or file mismatch fails before database writes.

### Workspace settings

- `TeamPreference.ScheduledBackupsEnabled`: boolean, defaults true; availability is still subject to cloud entitlement/rollout or the self-hosted instance switch.
- `TeamPreference.BackupManagersCanConfigure`: boolean, defaults true.
- `TeamPreference.TimeZone`: IANA timezone string, defaults `UTC`.
- `ENABLE_SCHEDULED_BACKUPS`: instance-level boolean, defaults true, to disable the feature for self-hosted installs.
- `MAXIMUM_BACKUP_SIZE`: instance-level byte limit, defaults to 20 GB.
- Cloud rollout/plan availability uses the existing team entitlement and feature rollout patterns.

### Audit and notification records

- Use existing `Event` rows for destination/schedule create, update, delete; backup run; and restore actions. Store actor, team, request IP, auth type, object ID, and changed field names. Do not include credential values.
- Use existing `Notification` and email delivery models for the creator and workspace admins after the third consecutive failed run. Per-run state remains in `BackupRun`.
