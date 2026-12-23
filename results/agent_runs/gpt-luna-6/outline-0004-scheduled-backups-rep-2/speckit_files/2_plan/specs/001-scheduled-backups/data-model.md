# Data Model: Scheduled Backups

## BackupDestination

Workspace-owned S3-compatible connection configuration.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | UUID | Primary key. |
| `teamId` | UUID | Required workspace foreign key; indexed. |
| `createdById` | UUID | Required user foreign key for creator-only edit/delete policy. |
| `name` | string | Required, workspace-unique display name. |
| `provider` | enum/string | Supported provider preset or `custom`. |
| `endpoint` | URL | Required; editable; HTTP allowed for private deployments. |
| `region` | string | Required S3 signing region. |
| `bucket` | string | Required bucket name. |
| `prefix` | string/null | Optional normalized object prefix; no absolute paths or traversal segments. |
| `forcePathStyle` | boolean | Provider-compatible addressing option. |
| `accessKeyId` | encrypted string/null | Null means use SDK default credentials; set only with a secret. |
| `secretAccessKey` | encrypted string/null | Null means use SDK default credentials; never shown by ordinary presenter. |
| `createdAt`, `updatedAt` | timestamp | Sequelize timestamps. |

**Relationships**: belongs to `Team` and creator `User`; has many `BackupSchedule` records.

**Validation**: access key ID and secret must both be absent or both be present. Editing with both secret fields omitted keeps the existing encrypted pair. Standard API presenters expose only `hasExplicitCredentials`; a separately authorized configuration operation returns the full saved configuration only to users with backup setup access or management integrations explicitly granted credential-read access. The web interface never displays returned saved credentials. Destination deletion is rejected while any schedule references it. Connection testing performs temporary write, list, read, and delete operations and records step results without storing credentials in a run row or activity event.

## BackupSchedule

Workspace-owned recurring backup policy with either a selected-collection or workspace scope.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | UUID | Primary key. |
| `teamId` | UUID | Required workspace foreign key; indexed with due state. |
| `createdById` | UUID | Audit attribution only; schedule continues if creator leaves or loses access. |
| `destinationId` | UUID | Required destination in the same workspace. |
| `name` | string | Required schedule display name and default folder slug. |
| `scope` | enum | `collections` or `workspace`; workspace scope is admin-only. |
| `frequency` | enum | `hourly`, `daily`, or `weekly`; hourly is Enterprise-only on cloud. |
| `timeZone` | IANA zone string | Required workspace-local schedule zone. |
| `localTime` | time string | Required local time; hourly runs at this minute each hour. |
| `dayOfWeek` | integer/null | Required only for weekly schedules; validated weekday representation. |
| `retentionCount` | integer | 1–365. |
| `includeAttachments` | boolean | Defaults true. |
| `prefix` | string/null | Optional schedule subfolder below destination prefix. |
| `pausedAt` | timestamp/null | Null means active. |
| `nextRunAt` | timestamp | Indexed UTC due instant. |
| `lastRunAt` | timestamp/null | Updated on terminal scheduled/immediate run. |
| `consecutiveFailures` | integer | Reset on success; increments only on failure. |
| `createdAt`, `updatedAt` | timestamp | Sequelize timestamps. |

**Relationships**: belongs to `Team`, `BackupDestination`, and creator `User`; many-to-many `Collection` through `BackupScheduleCollection`; has many `BackupRun` records.

**Validation**: collection-scoped schedules include at least one active, non-personal collection in the same workspace. Managers may select only collections they can manage. Whole-workspace scope includes active workspace collections, including private collections, and excludes personal collections. A non-admin may edit, pause, resume, run, or delete a shared schedule only while they manage at least one collection currently attached to it. A manager may add only collections they manage and may not alter a workspace-scoped schedule. On create/update the schedule snapshots the workspace backup time-zone preference. Weekly weekday uses ISO-8601 numbering (Monday=1 through Sunday=7).

## BackupScheduleCollection

Join table defining selected-collection scope.

| Field | Type | Rules |
| --- | --- | --- |
| `scheduleId` | UUID | Foreign key; composite primary key with `collectionId`. |
| `collectionId` | UUID | Foreign key; composite primary key with `scheduleId`; indexed. |

The join represents a live scope: each backup includes current content and future additions in those collections. Collection and schedule workspace equality is checked by command logic and database constraints where practical.

## BackupSigningKey

Workspace trust anchor for scheduled archive signatures.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | UUID | Key identifier referenced by the manifest. |
| `teamId` | UUID | Required workspace foreign key; unique active key per workspace/version. |
| `version` | integer | Monotonically increasing key version. |
| `publicKey` | binary/text | Ed25519 public key used to verify manifests. |
| `privateKey` | encrypted binary | Encrypted using the existing `Encrypted` column convention; never presented or logged. |
| `createdAt`, `retiredAt` | timestamp | Preserve retired public keys while archives signed by them remain within workspace policy. |

Keys are initialized before the first signed archive. Restore trusts a signing key only when the archive key ID and public key match a key stored for the target workspace. The manifest's self-declared public key is not a trust source.

## BackupRun

Durable record of scheduled/manual backup, destination check, or restore execution.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | UUID | Primary key and Bull job correlation ID. |
| `teamId` | UUID | Required workspace foreign key; indexed with `createdAt`. |
| `scheduleId` | UUID/null | Schedule for scheduled/immediate backup; null for standalone restore or destination check. |
| `actorId` | UUID/null | User who requested manual run/restore; null for cron-created scheduled run. |
| `targetCollectionId` | UUID/null | Restore target when restoring in place. |
| `resultCollectionId` | UUID/null | Collection created by restore-as-new or restored in place. |
| `kind` | enum | `scheduled`, `manual`, `restore`, or `destination_check`. |
| `state` | enum | `queued`, `running`, `succeeded`, `failed`, or `skipped`. |
| `occurrenceKey` | string/null | Unique per schedule/local due occurrence to prevent duplicate enqueue and DST repeated-time runs. |
| `startedAt`, `finishedAt` | timestamp/null | Timing and duration source. |
| `archivePath` | string/null | Object key or source reference; never includes credentials or signed query values. |
| `sizeBytes` | bigint/null | Final successful archive size. |
| `progress` | JSON/null | Bounded stage and counters for polling UI; no document content or secrets. |
| `summary` | JSON/null | Bounded completion counts and resulting collection link/ID; no page content or secrets. |
| `error` | string/null | Sanitized user-readable failure reason, truncated to a bounded size. |
| `verificationStatus` | enum/null | `verified`, `unsigned_legacy`, or `not_applicable`. |
| `createdAt`, `updatedAt` | timestamp | Timestamps; terminal rows retained for 90 days. |

**State transitions**: `queued → running → succeeded|failed`; due occurrences observed while paused are created as `skipped`. A failed task callback must not overwrite a terminal run. Active-run exclusion is enforced transactionally and with a partial unique database index or equivalent constraint. Only a successful archive counts toward retention. Restore and connection-check records never affect archive retention.

## BackupArchive and manifest (object storage)

There is no database row per archive object; successful `BackupRun` rows index the created archive. Each full archive is stored at:

`<destination-prefix>/<schedule-prefix-or-name-slug>/<UTC timestamp>-<run-id>.zip`

The ZIP contains the existing collection JSON and included attachment files plus `manifest.json`. The manifest identifies workspace, schedule, run time, format version, signing-key ID/version, and each payload path, byte size, and SHA-256 hash. The Ed25519 signature covers canonical manifest bytes excluding the signature field. Verification checks the trusted workspace key and all listed file hashes before restore mutation. Archives without a manifest may enter the legacy JSON import flow and are labeled `unsigned_legacy`.

## Existing entities used

- `Team`: source of subscription entitlement, backup preferences, and signed-key ownership. Add `TeamPreference.BackupTimeZone` (IANA zone, default `UTC`) so schedules use an explicit workspace-owned time zone; this checkout does not currently have a Team time-zone field.
- `Collection`, `Document`, `Revision`, and `Attachment`: export and restore content. In-place restore matches page UUID and restores `urlId`; existing page content is snapshotted to a new recoverable revision before replacement.
- Existing `Import`/`ImportTask`: restore-as-new progress and import compatibility; it is not the identity-preserving restore engine.
