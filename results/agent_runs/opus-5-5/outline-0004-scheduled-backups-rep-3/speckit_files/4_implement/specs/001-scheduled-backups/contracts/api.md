# API Contract: Scheduled Backups

**Feature**: `001-scheduled-backups` | **Date**: 2026-12-12 | **Data model**: [../data-model.md](../data-model.md)

Outline's API is RPC-style: every endpoint is `POST /api/<resource>.<action>` with a JSON body, authenticated with a session cookie or API key, validated with a zod schema in `server/routes/api/<resource>/schema.ts`, and answered as `{ "data": …, "policies"?: […], "pagination"?: {…} }`. Errors use the existing error classes in `server/errors.ts` (`ValidationError` → 400, `AuthorizationError` → 403, `NotFoundError` → 404, `AuthenticationError` → 401) with `{ "ok": false, "error": "<code>", "message": "<user-friendly>" }`.

Router modules: `server/routes/api/backupDestinations/`, `server/routes/api/backupSchedules/`, `server/routes/api/backupRuns/`, registered in `server/routes/api/index.ts`. Each mutating route uses the `transaction()` middleware; long work is scheduled from `afterCommit`.

**Common preconditions** (all endpoints): `BackupHelper.isAvailable(team)` must be true, otherwise `403 authorization_error` "Scheduled backups are not available for this workspace". Non-admins additionally need `TeamPreference.ManagersCanSetUpBackups` and to manage at least one collection. Viewers and guests always receive 403 (FR-037). Mutations are rate-limited with `rateLimiter(RateLimiterStrategy.TenPerMinute)`; `backupDestinations.check` uses `RateLimiterStrategy.TenPerMinute` per user as well.

Secrets: no response ever contains `secretAccessKey` (FR-008). Requests containing it are never logged (the Logger's sanitizer and request logging already filter `secret*` keys; tests assert this).

---

## Shared shapes

### BackupDestination (response)

```json
{
  "id": "uuid",
  "name": "Corp archive bucket",
  "provider": "aws",
  "endpoint": "https://s3.eu-west-1.amazonaws.com",
  "region": "eu-west-1",
  "bucket": "acme-outline-backups",
  "prefix": "outline",
  "forcePathStyle": false,
  "useServerCredentials": false,
  "accessKeyId": "AKIA…",
  "hasSecret": true,
  "secretLastFour": "9xQz",
  "secretUpdatedAt": "2026-12-12T10:00:00.000Z",
  "lastCheckedAt": "2026-12-12T10:01:00.000Z",
  "lastCheckResult": { "ok": true, "checkedAt": "…", "steps": [ … ] },
  "createdBy": { "id": "uuid", "name": "Ana" },
  "createdAt": "…",
  "updatedAt": "…"
}
```

### BackupCheckResult

```json
{
  "ok": false,
  "checkedAt": "2026-12-12T10:01:00.000Z",
  "steps": [
    { "step": "write", "status": "fail", "durationMs": 312, "httpStatus": 403, "code": "SignatureDoesNotMatch", "message": "The request signature we calculated does not match the signature you provided." },
    { "step": "list", "status": "not_run" },
    { "step": "read", "status": "not_run" },
    { "step": "delete", "status": "not_run" }
  ]
}
```

`message` is plain text, at most 2,000 characters; a timeout yields `"Timed out"` (20 s per step).

### BackupSchedule (response)

```json
{
  "id": "uuid",
  "name": "Nightly — departments",
  "destinationId": "uuid",
  "folder": "nightly-departments",
  "path": "outline/nightly-departments/",
  "wholeWorkspace": false,
  "collections": [ { "id": "uuid", "name": "Finance" } ],
  "hiddenCollectionCount": 2,
  "frequency": "daily",
  "hour": 2,
  "weekday": null,
  "timezone": "Europe/Berlin",
  "retention": 30,
  "includeAttachments": true,
  "paused": false,
  "nextRunAt": "…",
  "lastRunAt": "…",
  "lastSuccessAt": "…",
  "consecutiveFailures": 0,
  "createdBy": { "id": "uuid", "name": "Priya" },
  "createdAt": "…",
  "updatedAt": "…"
}
```

`collections` contains only collections the viewer can read; the rest are counted in `hiddenCollectionCount` (FR-015). Policies returned per schedule: `update`, `updateDestination`, `addCollections`, `removeCollections`, `delete`, `run`.

### BackupRun (response)

```json
{
  "id": "uuid",
  "type": "backup",
  "trigger": "scheduled",
  "scheduleId": "uuid",
  "scheduleName": "Nightly — departments",
  "state": "complete",
  "skipReason": null,
  "error": null,
  "archiveKey": "outline/nightly-departments/2026-12-12T020004Z.zip",
  "archiveSize": 104857600,
  "verified": null,
  "progress": null,
  "summary": { "collectionIds": ["…"], "skippedCollectionIds": [] },
  "createdBy": null,
  "startedAt": "…",
  "completedAt": "…",
  "createdAt": "…"
}
```

For restores, `verified` is `verified` | `unverified` | `none` ("Created outside Scheduled Backups"), `progress` is `{ documents, attachments }`, and `summary` is `{ created, restored, updated, unchanged, skipped: [{ id, title, reason }], collectionId }`. `summary.skipped[].title` is omitted when the page belongs to a collection the viewer cannot read or to another workspace.

---

## backupDestinations

| Endpoint | Auth / policy | Body | Response |
|---|---|---|---|
| `backupDestinations.list` | `listBackupDestinations` on team | `{ offset?, limit? }` | `BackupDestination[]` (all destinations of the workspace, FR-006) |
| `backupDestinations.info` | `read` on destination | `{ id }` | `BackupDestination` |
| `backupDestinations.create` | `createBackupDestination` on team; `useServerCredentials` requires admin and instance opt-in | `{ name, provider, endpoint, region, bucket, prefix?, forcePathStyle, accessKeyId?, secretAccessKey?, useServerCredentials? }` | `BackupDestination` |
| `backupDestinations.update` | `update` on destination (admin or creator, FR-009) | `{ id, …any create field }` — empty/omitted `secretAccessKey` keeps the stored secret (FR-007) | `BackupDestination` |
| `backupDestinations.delete` | `delete` on destination (admin or creator) | `{ id }` | `{ success: true }`; `400 validation_error` "This destination is used by Litigation weekly and 2 other schedules" when referenced (US1 #8) |
| `backupDestinations.check` | saved: `read` on destination; unsaved: `createBackupDestination` | `{ id }` **or** `{ id?, name?, provider, endpoint, region, bucket, prefix?, forcePathStyle, accessKeyId?, secretAccessKey?, useServerCredentials? }` (with `id`, missing secret falls back to the stored one) | `BackupCheckResult`; when `id` is given and no inline settings differ, persists `lastCheckedAt`/`lastCheckResult` |

Validation errors (400):
- `endpoint` not `http(s)`, contains credentials/query/fragment → "Enter a valid endpoint URL."
- endpoint resolves to a disallowed address → "This address is not allowed. The instance administrator can allow it." (FR-003; no connection attempted).
- missing keys when server credentials are not enabled/allowed → "An access key is required." (US1 #5).
- prefix with `..`, leading `/`, control characters → "The folder prefix is not allowed."

---

## backupSchedules

| Endpoint | Policy | Body | Response |
|---|---|---|---|
| `backupSchedules.list` | `listBackupSchedules` on team; returns schedules the actor can view (admins: all; managers: those containing ≥1 collection they manage, plus ones they created if still permitted) | `{ collectionId?, offset?, limit? }` | `BackupSchedule[]` |
| `backupSchedules.info` | `read` | `{ id }` | `BackupSchedule` |
| `backupSchedules.create` | `createBackupSchedule` on team; each collection: `update`; empty `collectionIds` admin-only; `frequency: "hourly"` requires `PlanFeature.HourlyBackups` on cloud | `{ name, destinationId, collectionIds: uuid[], folder?, frequency, hour?, weekday?, retention, includeAttachments? }` | `BackupSchedule` |
| `backupSchedules.update` | `update` (manages ≥1 collection or admin) for `name`, `frequency`, `hour`, `weekday`, `retention`, `includeAttachments`; `updateDestination` (manages all or admin) for `destinationId`, `folder`; `addCollectionIds` must all be managed; `removeCollectionIds` must all be managed; result may not be empty for non-admins | `{ id, name?, frequency?, hour?, weekday?, retention?, includeAttachments?, destinationId?, folder?, addCollectionIds?, removeCollectionIds?, collectionIds? (admin only, full replace; `[]` = whole workspace) }` | `BackupSchedule` |
| `backupSchedules.pause` | `update` | `{ id }` | `BackupSchedule` |
| `backupSchedules.resume` | `update` | `{ id }` | `BackupSchedule` (recomputes `nextRunAt`) |
| `backupSchedules.run` | `run` (= `update`) | `{ id }` | `BackupRun` (state `pending`); `400 validation_error` "A backup is already running for this schedule." if one is in progress (FR-017) |
| `backupSchedules.delete` | `delete` (manages all or admin) | `{ id }` | `{ success: true }` |

Validation errors (400): folder conflict "Another schedule already uses this folder in this destination." (FR-018); retention outside 1–365; `hour` outside 0–23; `weekday` outside 0–6; unknown or personal collection id; "Only admins can back up the whole workspace."; "You can only add collections you manage."; refusal messages for US5 #3/#4 explain which permission is missing.

---

## backupRuns

| Endpoint | Policy | Body | Response |
|---|---|---|---|
| `backupRuns.list` | schedule `read` (when `scheduleId`); otherwise `listBackupRuns` on team, filtered to runs the actor may view (admins: all; others: their own restores and runs of schedules they can view) | `{ scheduleId?, type?, offset?, limit? }` | `BackupRun[]`, newest first |
| `backupRuns.info` | `read` on run | `{ id }` | `BackupRun` |
| `backupRuns.archives` | `listArchives` on destination; non-admins only see archives whose folder belongs to a schedule they can `update` (FR-027) | `{ destinationId, cursor? }` | `{ archives: [{ key, size, lastModified, scheduleId?, scheduleName? }], nextCursor? }`, newest first; only keys matching the archive naming pattern |
| `backupRuns.inspect` | as `restore` | `{ destinationId, key }` **or** `{ attachmentId }` | `{ hasManifest: boolean, label?: "Created outside Scheduled Backups", collections: [{ archivedId, name, existsInWorkspace, canRead, documentCount }] }` — reads only `metadata.json` and collection headers, with `ZipHelper` limits |
| `backupRuns.restore` | `restore` (see below) | `{ destinationId, key }` **or** `{ attachmentId }`, plus `{ mode: "new" \| "in_place", archivedCollectionId? (required for in_place), targetCollectionId? (in_place; default = archived id if it still exists), allowUnverified? (admin only) }` | `BackupRun` (state `pending`) |

`restore` authorization (evaluated in the handler and again in the task, before any write):
1. Backups available; actor is admin or (managers toggle on and manager).
2. Non-admin: every archived collection id exists in the workspace and `can(actor, "read", collection)` (FR-031). Otherwise `403` "You don't have access to all collections in this archive."
3. `mode: "new"` → `can(actor, "createCollection", team)`.
4. `mode: "in_place"` → `can(actor, "update", targetCollection)`.
5. Destination archives: non-admins only for keys inside a folder of a schedule they can `update`.
6. `allowUnverified` is accepted only from admins and only bypasses a **signature** mismatch; any file hash mismatch always fails.

Upload source: the client uploads the zip with `attachments.create` using the existing `AttachmentPreset.WorkspaceImport` preset (existing size limit `FILE_STORAGE_IMPORT_MAX_SIZE`), then passes `attachmentId`.

Failure messages recorded on the run: "This archive was changed after it was created" (FR-029); "This file is not a valid Outline export"; existing ZIP limit messages ("The archive contains too many files…", size limit); "No collections to back up"; "The archive is larger than the maximum of 20 GB" (FR-022, value from env).

---

## teams (modified)

`teams.update` accepts `preferences.scheduledBackups` (boolean), `preferences.managersCanSetUpBackups` (boolean) and `preferences.timezone` (IANA name) — admin only (existing `update` on team policy). `presentTeam` returns them, and `presentPolicies` for the team includes the new abilities: `listBackupDestinations`, `createBackupDestination`, `createBackupSchedule`, `listBackupSchedules`, `listBackupRuns`, `restoreBackup`, `createHourlyBackupSchedule`.

## collections (modified)

`presentCollection` adds `lastBackedUpAt: string | null` (FR-023).

---

## WebSocket messages

| Event | Room | Payload | Purpose |
|---|---|---|---|
| `collections.backed_up` | each `collection-<id>` room (members who can read) | `{ collectionIds: uuid[], lastBackedUpAt: string }` | Live "Last backed up" update (FR-023) |
| `backupRuns.update` | `user-<id>` of the run's actor, and `team-<id>`-scoped admins | `BackupRun` (progress, state) | Live restore progress and run history (FR-035) |

## Audit events (`events` table)

| `name` | `modelId` | `data` (never secrets) |
|---|---|---|
| `backupDestinations.create` / `.update` / `.delete` | destination id | `{ name, provider, endpoint, bucket, prefix }`; `changes` lists field names, `secretAccessKey` only as a name |
| `backupSchedules.create` / `.update` / `.delete` | schedule id | `{ name, destinationId, collectionIds, frequency, hour, weekday, retention }` and changed field names |
| `backupSchedules.run` / `.pause` / `.resume` | schedule id | `{ name, runId? }` |
| `backupRuns.restore` | run id | `{ mode, source, targetCollectionId, archiveKey, verified, allowUnverified }` |

All are created with request context (`saveWithCtx` / `Event.createFromContext`) so `actorId` and `ip` are recorded (FR-039).

## Operator configuration (environment, `server/env.ts`)

| Variable | Default | Meaning |
|---|---|---|
| `SCHEDULED_BACKUPS_ENABLED` | `true` | Disables the whole feature when `false` (FR-038) |
| `SCHEDULED_BACKUPS_BETA` | `false` | Cloud only: require `TeamFlag.ScheduledBackups` |
| `BACKUP_SERVER_CREDENTIALS_ENABLED` | `false` | Self-hosted only: allow admins to create destinations using the server's default credential chain (FR-005); ignored when cloud-hosted |
| `BACKUP_MAX_ARCHIVE_SIZE` | `21474836480` (20 GB) | Maximum archive bytes (FR-022) |
| `BACKUP_RUN_TIMEOUT` | `21600` seconds | Runs stuck in `running` longer than this are failed |
| `ALLOWED_PRIVATE_IP_ADDRESSES` | — (existing) | Private addresses/CIDRs destinations may connect to (FR-003) |
