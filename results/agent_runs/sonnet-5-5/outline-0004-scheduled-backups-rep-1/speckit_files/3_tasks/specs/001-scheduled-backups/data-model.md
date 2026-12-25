# Data Model: Scheduled Backups

Sequelize models in `server/models/`, one migration per table group in `server/migrations/`. All ids are UUID; all tables carry `createdAt`/`updatedAt`; every row has `teamId` (FK → `teams`, indexed) and every query is scoped by it.

## BackupDestination (`backup_destinations`)

| Field | Type | Notes |
|---|---|---|
| id | uuid PK | |
| teamId | uuid FK | indexed |
| createdById | uuid FK users | who added; edit/delete limited to admins + this user (FR-009) |
| name | string(100) | required |
| provider | enum | `s3`, `r2`, `b2`, `wasabi`, `gcs`, `minio`, `other` |
| endpoint | string(2048) | URL, `https` or `http`; validated (SSRF rules, FR-005) |
| region | string(64) | |
| bucket | string(255) | not equal to instance file-storage bucket (FR-006) |
| prefix | string(512) nullable | no `.`/`..` segments, no leading `/`, max 512 (FR-010); stored normalized without trailing `/` |
| forcePathStyle | boolean | default per provider |
| accessKeyId | text nullable, `@Encrypted` | |
| secretAccessKey | text nullable, `@Encrypted` | never serialized |
| lastCheckAt | timestamp nullable | |
| lastCheckResult | jsonb nullable | `{ok, steps:[{name, ok, status?, body?}]}`, body truncated and redacted |

Validation: both credentials set together or both empty; empty only if `BACKUP_ALLOW_DEFAULT_CREDENTIALS` and not cloud. Delete refused while any schedule references it (FK `ON DELETE RESTRICT`, plus API check naming schedules).

## BackupSchedule (`backup_schedules`)

| Field | Type | Notes |
|---|---|---|
| id | uuid PK | |
| teamId | uuid FK | |
| createdById | uuid FK users, nullable `SET NULL` | runs continue if user gone (FR-014) |
| destinationId | uuid FK RESTRICT | |
| name | string(100) | |
| folderPrefix | string(255) nullable | extra folder; same validation as prefix |
| folder | string(512) | derived: `folderPrefix` or slug(name); unique per destination, no nesting (FR-013) |
| frequency | enum | `hourly`, `daily`, `weekly` |
| hour | smallint 0–23 | daily/weekly |
| weekday | smallint 0–6 nullable | weekly only |
| retention | smallint 1–365 | |
| includeAttachments | boolean | default true |
| allCollections | boolean | true = whole workspace (non-personal, incl. private); admin only (FR-012) |
| pausedAt | timestamp nullable | |
| nextRunAt | timestamp | indexed with `pausedAt`; computed in workspace time zone |
| lastRunAt / lastSuccessAt | timestamp nullable | |
| consecutiveFailures | smallint | default 0 |

Join `backup_schedule_collections(scheduleId, collectionId)` composite PK, FK cascade on schedule, `SET NULL`-free: deleting/archiving a collection simply leaves the row; runs skip missing/archived/deleted collections and note it (edge case). Invariant: `allCollections = true` ⇒ no join rows.

Validation/relations: Schedule belongsTo Destination, Team, User(creator); belongsToMany Collection; hasMany BackupRun.
Folder rule: reject if `folder` equals or is a path-prefix of/within another schedule folder in the same destination (compare with trailing `/`).

## BackupRun (`backup_runs`)

| Field | Type | Notes |
|---|---|---|
| id | uuid PK | |
| teamId | uuid FK | |
| type | enum | `backup`, `restore` |
| scheduleId | uuid nullable FK `SET NULL` | null for uploaded-zip restores |
| destinationId | uuid nullable FK `SET NULL` | |
| startedById | uuid nullable FK users | null for cron-triggered |
| trigger | enum | `scheduled`, `manual`, `restore` |
| state | enum | `queued`, `running`, `complete`, `failed`, `skipped` |
| skipReason | string nullable | e.g. `paused` ("Skipped because paused") |
| archiveKey | string(1024) nullable | full object key |
| sizeBytes | bigint nullable | |
| verified | boolean nullable | restore: signature/checksum outcome; backup: true when manifest written |
| verificationLabel | enum nullable | `verified`, `external` ("Created outside Scheduled Backups") |
| error | text nullable | provider error, truncated 4 KB, redacted |
| restoreMode | enum nullable | `in_place`, `new_collection` |
| targetCollectionId | uuid nullable | |
| progress | jsonb | `{pagesRestored, pagesSkipped, attachmentsRestored, attachmentsReused, skipped:[{id,reason}] (capped 200)}` |
| startedAt / completedAt | timestamp nullable | duration derived |

Indexes: `(teamId, createdAt)`, `(scheduleId, createdAt)`, partial unique `(scheduleId) WHERE type='backup' AND state IN ('queued','running')` (one in-flight run, FR-017). Rows deleted after 90 days (FR-037).

State transitions:
`queued → running → complete | failed`; `queued → skipped` (paused) is terminal. On task failure handlers reload the run under `FOR NO KEY UPDATE`, never overwriting a terminal state. Restore retries re-enter `running` from `running`/`queued` only.

## Existing model changes

- **Team preferences** (JSONB `preferences`): `TeamPreference.BackupsEnabled` (admin toggle), `TeamPreference.CollectionManagersCanBackup` (default `true`). No column change.
- **Collection presenter**: adds `lastBackedUpAt` (computed; no column).
- **Notification**: new `NotificationEventType.BackupFailed`; `Notification` gains nothing structural (reuses `data`/event fields; add nullable `backupScheduleId`-free approach: store schedule id in `data` JSON to avoid a migration).
- **Event**: new names (see research R17); `Event.changes` already supports changesets.

## Archive layout (not a DB entity)

```
<collection filename>.json     # existing CollectionJSONExport, pages carry id + urlId + parentDocumentId
uploads/<attachment key>       # attachment files when includeAttachments
metadata.json                  # exportVersion: 2, scheduleId, teamId, createdAt
manifest.json                  # {teamId, scheduleId, runAt, files:[{path, sha256, size}]}
manifest.sig                   # base64 HMAC-SHA256 of manifest.json bytes
```
