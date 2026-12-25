# Data Model: Scheduled Backups

All tables are team-scoped (`teamId` FK, indexed). One migration creates them (`yarn sequelize migration:create`). Workspace toggles use the existing `teams.preferences` JSON column (new keys `backupsEnabled`, `backupsManagersCanSetUp`, default on).

## backup_destinations
| Field | Type | Notes |
|-------|------|-------|
| id | UUID PK | |
| teamId | UUID FK | |
| createdById | UUID FK users | Edit/delete allowed for admins and this user |
| name | string(100) | |
| provider | enum | s3, r2, b2, wasabi, gcs, minio, other |
| endpoint | string | validated per FR-010 |
| region | string | |
| bucket | string | |
| prefix | string, nullable | no traversal, leading slash or control chars |
| forcePathStyle | boolean | |
| accessKeyId | string, nullable | null means server default credentials (operator-gated) |
| secretAccessKey | encrypted text, nullable | never serialized |
| secretLast4 | string(4), nullable | |
| lastCheck | JSONB, nullable | per-step results, truncated plain-text errors |
| createdAt, updatedAt, deletedAt | | |

Rules: delete refused while any schedule references it (FR-006). Empty secret on update keeps the stored value (FR-005).

## backup_schedules
| Field | Type | Notes |
|-------|------|-------|
| id | UUID PK | |
| teamId | UUID FK | |
| createdById | UUID FK users | informational only; schedule outlives the user |
| destinationId | UUID FK | |
| name | string(100) | |
| folder | string, nullable | extra folder, validated |
| folderSlug | string | resolved folder, unique per (destinationId, folderSlug); no schedule folder may be a path prefix of another in the same destination |
| scope | enum | collections, workspace |
| frequency | enum | hourly, daily, weekly |
| hour, minute | smallint | local time of day (daily, weekly) |
| dayOfWeek | smallint, nullable | weekly |
| retention | smallint | 1 to 365 |
| includeAttachments | boolean | default true |
| paused | boolean | |
| nextRunAt | timestamp | indexed with paused |
| lastScheduledFor | timestamp, nullable | DST dedupe |
| consecutiveFailures | smallint | reset on success |
| lastRunAt, lastSuccessAt | timestamp, nullable | |
| createdAt, updatedAt, deletedAt | | |

## backup_schedule_collections
Join of schedule and collection: `scheduleId`, `collectionId`, `lastBackedUpAt`. Composite unique key. Absent rows with `scope = workspace` mean all non-personal collections.

## backup_runs
| Field | Type | Notes |
|-------|------|-------|
| id | UUID PK | |
| teamId | UUID FK | |
| type | enum | backup, restore |
| scheduleId | UUID FK, nullable | |
| initiatedById | UUID FK, nullable | null for scheduled runs |
| destinationId | UUID FK, nullable | |
| state | enum | queued, running, complete, failed, skipped, cancelled |
| mode | enum, nullable | newCollection, inPlace (restore) |
| archivePath | string, nullable | |
| sizeBytes | bigint, nullable | |
| verification | enum, nullable | verified, unsigned, failed |
| progress | JSONB | pages, attachments: restored, skipped, failed counts |
| summary | JSONB, nullable | skipped and failed items for restore |
| error | text, nullable | truncated, secrets redacted |
| startedAt, finishedAt | timestamp | |
| createdAt | timestamp | cleanup at 90 days |

Indexes: partial unique `(scheduleId) WHERE state IN ('queued','running') AND type='backup'`; `(teamId, createdAt)`.

## State transitions
- Backup run: queued → running → complete | failed; paused due schedule creates a `skipped` run directly.
- Restore run: queued → running → complete | failed | cancelled. Completed items are kept on failure.
- Schedule: active ⇄ paused; `consecutiveFailures` reaches 3 triggers notification once per streak.

## Manifest (inside archive, not a table)
`manifest.json`: `{ version, workspaceId, scheduleId, createdAt, keyId, files: [{path, sha256}] }`; `manifest.sig`: hex HMAC.
