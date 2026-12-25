# Data Model: Scheduled Backups

All tables are workspace scoped (`teamId` FK, indexed). Ids are UUIDs. Models live in `server/models/`.

## BackupDestination (`backup_destinations`)

| Field | Type | Notes |
|---|---|---|
| id | uuid PK | |
| teamId | uuid FK teams | index |
| createdById | uuid FK users, nullable | set null on user delete |
| name | string(100) | unique per team |
| provider | enum | `s3`, `r2`, `b2`, `wasabi`, `gcs`, `minio`, `other` |
| endpoint | string, nullable | validated URL; `http` allowed (FR-004a applies at connect) |
| region | string | |
| bucket | string | |
| prefix | string | normalized, no `..`, no leading `/`, no empty segments |
| forcePathStyle | boolean | |
| accessKeyId | string, nullable | stored plain; only hint returned |
| secretAccessKey | bytea, nullable | `@Encrypted`, write-only |
| useServerCredentials | boolean | true when both key fields empty (self-hosted, admin only) |
| lastCheck | jsonb, nullable | `{ ranAt, ok, steps: [{ step, ok, status?, body? }] }`, body redacted |
| createdAt, updatedAt | timestamps | |

Derived (not stored): `accessKeyIdHint`, `secretHint`, `secretFingerprint`.

Validation: endpoint scheme in {http, https}; bucket 3-255 chars; cloud rejects private hosts (also at connect time); server credentials rejected on cloud, for non-admins, and when targeting Outline's own bucket. Delete is blocked while any schedule references it (FK `RESTRICT`).

## BackupSchedule (`backup_schedules`)

| Field | Type | Notes |
|---|---|---|
| id | uuid PK | |
| teamId | uuid FK | index |
| createdById | uuid FK users, nullable | informational; runs never depend on it |
| destinationId | uuid FK backup_destinations | `RESTRICT` |
| name | string(100) | |
| collectionIds | uuid[] | empty means whole workspace (admin only, personal collections excluded); replaced, never mutated |
| prefix | string, nullable | optional extra prefix; folder slug defaults to name slug |
| folder | string | resolved `<destination prefix>/<prefix or slug>`, stored for overlap checks |
| frequency | enum | `hourly`, `daily`, `weekly` |
| hour, minute | smallint | for daily/weekly |
| dayOfWeek | smallint, nullable | weekly, 0-6 |
| timezone | string | IANA name, validated |
| retention | smallint | 1-365 |
| includeAttachments | boolean | default true |
| paused | boolean | |
| pausedReason | string, nullable | e.g. `no_collections`, `plan_downgrade` |
| nextRunAt | timestamp, nullable | null when paused |
| lastRunAt, lastSuccessAt | timestamps, nullable | drives "Last backed up" |
| consecutiveFailures | smallint | reset on success |
| failureNotifiedAt | timestamp, nullable | one alert per streak |

Indexes: `(teamId)`, partial `(nextRunAt) WHERE paused = false`, unique `(destinationId, folder)` plus an application-level prefix-overlap check (one folder may not be a path prefix of another) in a transaction with a lock on the destination row.

Rules:
- Collection deleted: removed from `collectionIds`. If a schedule that had collections ends up with none, set `paused = true`, `pausedReason = "no_collections"`. Whole-workspace is only ever set explicitly (a separate `wholeWorkspace` boolean is stored so an emptied list cannot be reinterpreted).
- Hence field `wholeWorkspace boolean` (default false) is added, and `collectionIds` is `[]` when it is true.

## BackupRun (`backup_runs`)

| Field | Type | Notes |
|---|---|---|
| id | uuid PK | |
| teamId | uuid FK | index |
| scheduleId | uuid FK, nullable | null for uploaded-archive restores; set null on schedule delete |
| type | enum | `backup`, `restore` |
| trigger | enum | `schedule`, `manual` (backup); `user` (restore) |
| initiatedById | uuid FK users, nullable | |
| state | enum | `queued`, `running`, `complete`, `failed`, `skipped` |
| skipReason | string, nullable | `paused` |
| archivePath | string, nullable | key within bucket |
| archiveSize | bigint, nullable | |
| collectionSnapshot | jsonb | ids and names at run time; records dropped collections |
| restore | jsonb, nullable | `{ mode, targetCollectionId, verification, signed, progress: {pages, pagesTotal, attachments, attachmentsTotal}, skipped: [{documentId, reason}], summary }` |
| error | text, nullable | sanitized provider error |
| startedAt, completedAt | timestamps | duration derived |
| createdAt | timestamp | 90-day retention |

Indexes: `(scheduleId, createdAt DESC)`, `(teamId, createdAt)`, unique partial `(scheduleId) WHERE type='backup' AND state IN ('queued','running')` to enforce one active run per schedule (FR-014).

State transitions: `queued → running → complete | failed`; `queued → skipped` (paused). Terminal states are preserved: late failure callbacks reload under a row lock and never overwrite `complete`.

## Team preferences (existing JSONB `preferences`)

`TeamPreference.BackupsEnabled` (boolean, default false), `TeamPreference.CollectionManagersCanBackup` (boolean, default true). No migration needed.

## Archive manifest (not a table)

`manifest.json`: `{ manifestVersion: 1, workspaceId, scheduleId, runId, createdAt, files: [{path, sha256, size}], signature }`. Contract in [contracts/api.md](./contracts/api.md).

## Permission matrix

| Action | Admin | Manager of all collections in schedule | Manager of some | Other member |
|---|---|---|---|---|
| Create destination | yes | yes (setting on) | yes (setting on) | no |
| Use destination | yes | yes | yes | no |
| Edit/delete destination | yes | only if creator | only if creator | no |
| Server credentials | self-hosted only | no | no | no |
| Create whole-workspace schedule | yes | no | no | no |
| Edit name/timing, pause, run now, change own collections | yes | yes | yes | no |
| Change destination/prefix/retention, delete | yes | yes | no | no |
| View schedule and history | yes | yes | yes | no |
| Browse archives | all | schedules fully managed | schedules fully managed | no |
| Restore in place | yes | target manager | target manager | no |
| Restore new collection | yes | if can create collections, readable content only | same | same |
| Unsigned in-destination archive | admin, with confirmation | no | no | no |

Collection "Last backed up" is returned on `collections.info` to anyone who can read the collection (`lastBackedUpAt`, computed from active schedules).
