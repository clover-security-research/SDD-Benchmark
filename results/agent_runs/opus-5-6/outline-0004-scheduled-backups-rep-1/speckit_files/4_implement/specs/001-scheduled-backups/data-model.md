# Data Model: Scheduled Backups

**Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Decisions**: [research.md](./research.md)

All new models extend `IdModel` (`id`, `createdAt`, `updatedAt`) and use hard deletes, so a deleted destination does not leave its secret behind. Every table has a `teamId` foreign key with `ON DELETE CASCADE`. Enums are stored as strings and validated with `@IsIn`, like `Import.state`, so adding a value needs no database change. Shared enums live in `shared/types/backups.ts`.

```text
teams ──< backup_destinations ──< backup_schedules ──< backup_schedule_collections >── collections
                 │                       │
                 │                       ├──< backup_runs
                 └──< backup_archives >──┘         (a backup run has 0..1 archive)
```

## BackupDestination (`backup_destinations`)

| Field | Type | Rules |
| ----- | ---- | ----- |
| `teamId` | UUID | Required |
| `createdById` | UUID, null | `SET NULL` on user delete. "Who added it" |
| `name` | string | 1–100 characters |
| `provider` | string | `s3`, `r2`, `b2`, `wasabi`, `gcs`, `minio`, `other` |
| `endpoint` | string | URL origin only: `http` or `https`, no credentials, path, query or fragment. `https` only on cloud |
| `region` | string | 1–64 characters, `[A-Za-z0-9-]` |
| `bucket` | string | S3 bucket name syntax, 3–63 characters |
| `prefix` | string | Default `""`. See [path rules](#path-rules) |
| `forcePathStyle` | boolean | Required |
| `credentialType` | string | `keys` or `server` (FR-010) |
| `accessKeyId` | string, null | Required for `keys`. `@SkipChangeset` |
| `secretAccessKey` | BLOB, null | `@Encrypted`, required for `keys`. Read only by `BackupStorage`; never presented |
| `secretChangedAt` | date, null | Set whenever a secret is saved |
| `lastCheck` | JSONB, null | `{ checkedAt, ok, steps }`, using sanitized errors |

**Indexes**: `teamId`; `createdById`.

**Rules**

- Changing `endpoint` or `accessKeyId` requires a new secret in the same request (FR-014).
- Changing `endpoint`, `region`, `bucket`, `prefix`, `forcePathStyle`, `credentialType` or either key is a **connection change**. A non-admin may make one only if every schedule using the destination covers only collections they manage (FR-016).
- Changing `endpoint`, `bucket` or `prefix` repeats the folder overlap check for all its schedules.
- Delete is refused while any schedule references it (FR-017). The schedule foreign key is `ON DELETE RESTRICT` as a second safeguard.
- `location` (derived, not stored) is the normalized endpoint host and port plus the bucket. It identifies the same bucket across destinations.

## BackupSchedule (`backup_schedules`)

| Field | Type | Rules |
| ----- | ---- | ----- |
| `teamId` | UUID | Required |
| `destinationId` | UUID | Same workspace. `RESTRICT` |
| `createdById` | UUID, null | `SET NULL` on user delete |
| `name` | string | 1–100 characters |
| `scope` | string | `collections` or `workspace`. Always explicit |
| `prefix` | string, null | As entered |
| `folder` | string | Set from `prefix` or the slug of `name`; does not change on rename. Falls back to `backup-<first 8 characters of id>` when the name has no usable characters |
| `frequency` | string | `hourly`, `daily`, `weekly` |
| `timeOfDay` | string, null | `HH:mm`. Required for daily and weekly |
| `dayOfWeek` | integer, null | 0 (Sunday) to 6. Required for weekly |
| `timezone` | string | Valid IANA name |
| `retention` | integer | 1–365 |
| `includeAttachments` | boolean | Default `true` |
| `nextRunAt` | date | Always the next future time |
| `pausedAt`, `pausedById` | date / UUID, null | |
| `consecutiveFailures` | integer | Default 0. Reset by a successful run |
| `failureNotifiedAt` | date, null | Set when the third failure is reported; cleared by success |
| `lastSucceededAt` | date, null | |
| `reviewRequiredAt` | date, null | Set while a review is needed |
| `reviewReasons` | JSONB | `[{ userId, role: "creator" \| "destination", reason: "suspended" \| "removed" \| "no_access" }]` |
| `reviewAcknowledged` | JSONB | Same shape; reasons an admin confirmed |

**Indexes**: `nextRunAt`; `teamId`; `destinationId`; `createdById`.

**Rules**

- `collections` scope needs at least one row in `backup_schedule_collections`; `workspace` scope has none. Both are written in one transaction.
- A folder must not equal, contain or lie inside another schedule's folder at the same `location`. Compare full paths by segment (`a/b` does not contain `a/bc`). Creation and edits take the advisory lock `backups:<teamId>` first.
- If two schedules conflict, the error names the other schedule only if the user may view it.
- `hourly` on cloud requires `PlanFeature.HourlyBackups`, both when saving and when due.
- Changing timing recalculates `nextRunAt`.
- JSON fields are replaced, never mutated in place.

### BackupScheduleCollection (`backup_schedule_collections`)

`id`, `scheduleId` (`CASCADE`), `collectionId` (`CASCADE`), `createdAt`. Unique on (`scheduleId`, `collectionId`); index on `collectionId`.

Deleting a collection in the app is a soft delete, so the row and the collection's name remain and runs can name what was left out. Rows disappear only with permanent deletion of the workspace.

## BackupRun (`backup_runs`)

One table for backups and restores, as in the spec's entity.

| Field | Type | Applies to | Notes |
| ----- | ---- | ---------- | ----- |
| `teamId` | UUID | both | |
| `type` | string | both | `backup` or `restore` |
| `state` | string | both | See transitions |
| `startedById` | UUID, null | both | Null for scheduled runs. `SET NULL` |
| `destinationId` | UUID, null | both | `SET NULL` |
| `scheduleId` | UUID, null | backup | `SET NULL` |
| `trigger` | string, null | backup | `scheduled` or `manual` |
| `scheduledFor` | date, null | backup | The due time |
| `startedAt`, `finishedAt`, `heartbeatAt` | date, null | both | Duration is derived |
| `collections` | JSONB | both | `[{ id, name, status: "included" \| "deleted" \| "archived" \| "personal" }]` |
| `archiveKey`, `archiveSize` | string / BIGINT, null | both | |
| `uploadId` | string, null | backup | Unfinished multipart upload. Never presented |
| `progress` | JSONB, null | both | `{ stage, done, total }` |
| `result` | JSONB, null | both | See below |
| `warning`, `error` | string, null | both | Sanitized, at most 1,000 characters |
| `mode` | string, null | restore | `new_collection` or `in_place` |
| `attachmentId` | UUID, null | restore | The uploaded archive. `SET NULL` |
| `sourceCollectionId` | UUID, null | restore | Id inside the archive, not a foreign key |
| `targetCollectionId` | UUID, null | restore | In place: the target. New: set when created. `SET NULL` |
| `archive` | JSONB, null | restore | `{ scheduleName, runAt, collections: [{ id, name }] }`, as described by the archive itself |
| `verified` | boolean, null | restore | False for "Created outside Scheduled Backups" |
| `acceptedUnverified` | boolean, null | restore | The explicit confirmation |
| `archiveHash` | string, null | restore | Hash of the manifest, or of the file when unverified |
| `expiresAt` | date, null | restore | End of a prepared run |

**Indexes**

- (`teamId`, `type`, `createdAt`); (`scheduleId`, `createdAt`); `createdAt` for cleanup; `heartbeatAt` where `state` is `preparing` or `running`.
- Unique on `scheduleId` where `type = 'backup'` and `state` in (`pending`, `running`). Enforces FR-033.
- Unique on `targetCollectionId` where `mode = 'in_place'` and `state` in (`pending`, `running`). Enforces FR-064.

**`result` for a backup**: `{ documents, attachments, missingAttachments: [{ id, name, collectionId }] }`. Lists hold at most 1,000 items plus the full count.

**`result` for a restore** (also the preview): counts of `updated`, `unchanged`, `broughtBack`, `created`, `moved`, `skipped`, `newAddress`, `placedAtRoot`, `publiclyLinked`; attachments `reused`, `uploaded`, `missing`; and `items: [{ id, title, outcome, reason }]`. A page that is both updated and moved counts once, as moved. Titles come from the archive. A reason never says which page or workspace uses an id.

### State transitions

```text
Backup:   pending ──> running ──> complete          (a warning may be set)
             │           └──────> failed
             └──────────────────> failed
          skipped                                   (created as final: paused or already running)

Restore:  preparing ──> ready ──> pending ──> running ──> complete
              │           │          │           └──────> failed
              └─> failed  └> expired └──────────────────> failed
```

- Each transition is an update conditional on the current state. No rows updated means that another process already ended the run.
- `preparing` or `running` with no heartbeat for 5 minutes becomes `failed` ("The server stopped during this run").
- A failed backup increases `consecutiveFailures` in the same transaction. Skipped runs do not change it.
- Runs are deleted after 90 days. Archives are kept, with `runId` set to null.

## BackupArchive (`backup_archives`)

The record of what Outline wrote. It is used for retention, for access checks and for the archive list.

| Field | Type | Notes |
| ----- | ---- | ----- |
| `teamId` | UUID | |
| `destinationId` | UUID, null | `SET NULL`. Lookups use `location` and `key`, so records outlive a deleted destination |
| `scheduleId`, `runId` | UUID, null | `SET NULL` |
| `scheduleName`, `folder` | string | As signed in the manifest |
| `location` | string | Bucket location at the time of writing |
| `key` | string | Full object key |
| `size` | BIGINT | |
| `runAt` | date | As signed in the manifest |
| `collectionIds` | UUID[] | Basis of the access checks in FR-045 |
| `collections` | JSONB | `[{ id, name }]` |
| `manifestHash` | string | SHA-256 |
| `missingAt` | date, null | Not found in the bucket |
| `deletedAt` | date, null | Removed by retention |

**Indexes**: unique (`teamId`, `location`, `key`); (`scheduleId`, `runAt`); GIN on `collectionIds`.

**Retention**: after a complete run, take rows where `scheduleId` matches, `location` and folder path are the schedule's current ones, and `missingAt` and `deletedAt` are null. First mark rows whose object no longer exists. Then delete the oldest beyond `retention`. Failure sets the run's `warning`. Records that match nothing current are never used for deletion.

## Changes to existing models

| Model | Change |
| ----- | ------ |
| `Collection` | `lastBackedUpAt` (date, null, `@SkipChangeset`). Updated with `hooks: false, silent: true`. Presented only when not public, and left out of JSON exports |
| `Notification` | `backupScheduleId` (UUID, null, `CASCADE`, partial index) |
| `Team` | `TeamFlag.ScheduledBackups`; preferences `ScheduledBackups` and `CollectionManagersCanBackup`, default `true` |
| `Revision` | `createFromDocument` accepts event options |

**Workspace deletion** (FR-070): `teamPermanentDeleter` deletes archives, runs, schedule collections, schedules, then destinations, before users and collections. It makes no request to customer storage. A run in progress stops at its next state check.

## Migrations

1. `create-backup-destinations`
2. `create-backup-schedules` (with `backup_schedule_collections`)
3. `create-backup-runs`
4. `create-backup-archives`
5. `add-last-backed-up-at-to-collections`
6. `add-backup-schedule-to-notifications` (index created concurrently)

All are additive. Rolling back drops the tables and leaves archives in customer storage.

## Path rules

Applied to destination and schedule prefixes:

- Leading and trailing slashes are removed; empty, `.` and `..` segments, backslashes and control characters are refused.
- Characters allowed in a segment: letters, digits, `!`, `_`, `.`, `*`, `'`, `(`, `)`, `-` and space.
- At most 512 characters.
- A key read from a request must start with the destination prefix followed by `/`, and pass the same segment rules.
