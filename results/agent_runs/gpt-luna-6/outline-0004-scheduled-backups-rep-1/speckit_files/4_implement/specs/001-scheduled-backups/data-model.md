# Data Model: Scheduled Backups

## BackupDestination

Workspace-owned connection to a customer S3-compatible bucket.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `teamId` | UUID | Required workspace foreign key; indexed. |
| `createdById` | UUID, nullable | Creator reference; nullable when the account is removed. Does not control worker execution. |
| `name` | string | Required, workspace-unique display name. |
| `provider` | enum/string | AWS S3, Cloudflare R2, Backblaze B2, Wasabi, GCS interoperability, MinIO, or generic S3-compatible. |
| `endpoint` | URL/string | Required editable S3 endpoint; validated to allowed HTTP(S) URL form. |
| `region` | string | Required AWS signing region/provider region. |
| `bucket` | string | Required bucket name. |
| `prefix` | string, nullable | Optional normalized destination prefix. |
| `forcePathStyle` | boolean | Required, default false. |
| `accessKeyId` | encrypted string, nullable | Encrypted at rest; omitted from presenters and audit data. Empty update preserves existing value. |
| `secretAccessKey` | encrypted string, nullable | Encrypted at rest; masked on reads; empty update preserves existing value. |
| `lastCheckAt` | timestamp, nullable | Most recent completed connection check. |
| `lastCheckOutcome` | enum, nullable | `success` or `failure`. |
| `lastCheckSteps` | JSONB, nullable | Per-step status and safe summary only; raw provider error body is returned to the checking caller but not persisted or logged. |
| timestamps | timestamps | Standard model timestamps and soft-delete behavior where consistent with workspace-owned settings. |

**Relationships**: Belongs to `Team` and optional creator `User`; has many `BackupSchedule` rows. Deletion is rejected while any schedule references the destination. Only the creator or a workspace admin may update/delete it.

## BackupSchedule

Workspace-owned definition of backup scope, recurrence, destination, and retention.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `teamId` | UUID | Required workspace foreign key; indexed. |
| `destinationId` | UUID | Required `BackupDestination` reference. |
| `createdById` | UUID, nullable | Original creator for audit and failure notification; nullable if removed. |
| `name` | string | Required display name. |
| `scope` | enum | `selectedCollections` or `workspace`; workspace scope is admin-only. |
| `pausedAt` | timestamp, nullable | Null means active. |
| `frequency` | enum | `hourly`, `daily`, or `weekly`; hourly requires Enterprise cloud eligibility. |
| `timeZone` | string | Required valid IANA timezone used to calculate local recurrence. |
| `localTime` | string | Required `HH:mm`; hourly schedules use its minute component each hour. |
| `dayOfWeek` | integer, nullable | Required for weekly schedules, ISO weekday 1–7. |
| `nextRunAt` | timestamp | Required next due instant in UTC; indexed with `pausedAt` for dispatcher scans. |
| `retentionCount` | integer | 1–365. |
| `includeAttachments` | boolean | Default true. |
| `archivePrefix` | string, nullable | Optional schedule-specific prefix, normalized and constrained beneath destination prefix. |
| timestamps | timestamps | Standard creation/update times. |

**Relationships**: Belongs to `Team`, `BackupDestination`, and optional creator. Has many `BackupRun` rows and many `Collection` rows through a join table. Whole-workspace scope has no collection join rows; at execution it selects all workspace collections and excludes personal collections. Selected scope is resolved at run time so pages and sub-pages added after schedule creation are captured.

**Validation and access rules**:

- Collection-manager-created schedules require one or more collections the actor can manage.
- Only admins can create or edit workspace scope.
- A manager can manage a shared schedule only for collections they are authorized to manage; accessible collection details and restore choices are filtered per request.
- Changing scope or frequency recalculates `nextRunAt` in the selected timezone.

## BackupScheduleCollection

Join model between schedules and selected collections.

| Field | Type | Rules |
|---|---|---|
| `scheduleId` | UUID | Required foreign key; composite primary key with `collectionId`. |
| `collectionId` | UUID | Required foreign key; indexed. |

Workspace-scope schedules do not use this join table. Collection deletion/removal updates or invalidates schedule membership according to the schedule edit command, with an audit event.

## BackupRun

One scheduled or manual backup attempt and its archive metadata.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key and stable task/archive identifier. |
| `teamId` | UUID | Required workspace foreign key; indexed. |
| `scheduleId` | UUID | Required owning schedule; indexed. |
| `actorId` | UUID, nullable | Present for a user-triggered run; null for automatic execution or removed user. |
| `trigger` | enum | `scheduled` or `manual`. |
| `status` | enum | `queued`, `running`, `succeeded`, `failed`, or `skipped`. |
| `startedAt` | timestamp, nullable | Run start time. |
| `completedAt` | timestamp, nullable | Terminal time. |
| `durationMs` | integer, nullable | Execution duration. |
| `archiveKey` | string, nullable | Object key under the owning destination and schedule prefix. |
| `archiveSize` | bigint, nullable | Compressed archive size in bytes. |
| `collectionIds` | JSONB/array | Snapshot of collection IDs included for access filtering and audit. |
| `errorCode` | string, nullable | Stable internal failure category. |
| `providerStatus` | integer/string, nullable | Provider status when applicable. |
| `providerDetails` | JSONB, nullable | Safe operational details; never credentials or raw secrets. |
| timestamps | timestamps | Creation and update times. |

**Relationships**: Belongs to `Team`, `BackupSchedule`, and optional actor. A PostgreSQL partial unique index on `scheduleId` for active states (`queued`, `running`) prevents overlapping runs across workers and request paths. Use a transactional row/lock claim when creating or starting a run. A paused due schedule creates a terminal `skipped` record without an archive.

Run records are retained at least 90 days. Metadata associated with an archive still within schedule retention can be retained as needed to display archive details and safely apply object retention.

## RestoreOperation

Durable progress and result for a user-requested archive restore.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `teamId` | UUID | Required workspace foreign key; indexed. |
| `createdById` | UUID | Required initiating user. |
| `sourceType` | enum | `destinationArchive` or `uploadedArchive`. |
| `destinationId` | UUID, nullable | Source destination for remote archive; reauthorized when fetched. |
| `archiveKey` | string, nullable | Remote source object key. |
| `uploadAttachmentId` | UUID, nullable | Temporary uploaded archive reference for user uploads. |
| `origin` | enum | `scheduled` or `external`; external for JSON export without a backup manifest. |
| `mode` | enum | `newCollection` or `inPlace`. |
| `sourceCollectionIds` | JSONB/array | Selected source collections, restricted to actor-accessible collection content. |
| `targetCollectionId` | UUID, nullable | Existing collection for in-place restoration; null for new-collection mode. |
| `status` | enum | `queued`, `validating`, `restoring`, `completed`, or `failed`. |
| `pagesTotal` / `pagesProcessed` | integer | Progress counters, default zero. |
| `attachmentsTotal` / `attachmentsProcessed` | integer | Progress counters, default zero. |
| `verification` | enum | `pending`, `verified`, `external`, or `failed`. |
| `summary` | JSONB, nullable | Counts of restored, recreated, reused, and skipped records; no inaccessible content. |
| `resultCollectionId` | UUID, nullable | Collection created or restored into, shown only if actor can access it. |
| `errorCode` / `errorMessage` | string, nullable | Safe user-facing failure. |
| `startedAt` / `completedAt` | timestamps | Progress and duration. |

**Relationships**: Belongs to `Team`, initiating `User`, optional source `BackupDestination`, optional upload attachment, and optional resulting `Collection`. A restore is reauthorized before data access and at each collection boundary; job execution does not confer new access. Archive integrity and schema preflight complete before page or attachment writes.

## Archive manifest

The manifest is an archive entry rather than a relational model. It contains a format version, key identifier, workspace/schedule/run IDs, UTC creation timestamp, and a deterministic list of every other ZIP entry with its normalized path, byte size, and SHA-256 checksum. An HMAC-SHA256 signature covers canonical manifest bytes. The manifest does not list or checksum itself. Verification keys are retained/configured by key identifier so key rotation can preserve existing archive readability.

## State transitions

```text
BackupRun: queued -> running -> succeeded | failed
          queued -----------------> skipped (paused at due time)

RestoreOperation: queued -> validating -> restoring -> completed
                           |              |
                           +------------> failed
```

Retryable task failures preserve idempotency using operation/run IDs. A terminal run never returns to active status; retries are represented by task attempts for that run or a new run record according to the failure boundary chosen in implementation. Consecutive failure counting resets after a successful backup and increments on failed runs only; skipped runs do not count as failures.
