# Contract: Backups API

**Feature**: [spec.md](../spec.md) | **Data model**: [data-model.md](../data-model.md) | **Date**: 2026-12-24

The API follows the repository's conventions: RESTful `POST` actions under `/api/`, JSON bodies and responses, Zod schemas in each route's `schema.ts`, presenters for output, and the standard error responses from `server/errors.ts`. Every route checks the caller's permission through a policy in `server/policies/backup.ts` before reading or writing data.

Route modules: `server/routes/api/backupDestinations/`, `server/routes/api/backupSchedules/`, `server/routes/api/backupRuns/`, `server/routes/api/backupArchives/`, `server/routes/api/backupRestores/`, each with `index.ts`, `schema.ts` and a colocated `*.test.ts`.

## Conventions for this contract

- **IDs**: all `id` values are canonical UUIDs. Routes that accept a slug are not used here; no document or collection slug is accepted, so no slug lookup is needed.
- **Secrets**: never returned. Destination responses contain `hasCredentials` and `secretLast4` only (spec Assumptions; FR-006).
- **Errors**: `400` validation, `401` unauthenticated, `403` not permitted by policy, `404` not found or not visible to the caller, `409` conflict (duplicate folder, run already in progress, restore already running for collection, destination in use), `422` archive verification failure, `413` archive over the size limit. Messages are user-friendly. Provider messages are included verbatim where the spec requires it (FR-003, FR-013).
- **Pagination**: list endpoints use the repository's `limit` and `offset` parameters.

## Feature availability

- If `BACKUP_ENABLED` is off, every endpoint returns `404`.
- Hourly schedule creation or update without the plan entitlement returns `403` with a message naming the plan.

## Destinations

### `POST /api/backupDestinations.list`

Lists all non-deleted destinations in the caller's workspace. Visible to admins and to collection managers while `collectionManagersCanManageBackups` is on (FR-005, FR-033). Others receive `403`.

**Response** `200`: `{ data: BackupDestination[], pagination }`

### `POST /api/backupDestinations.info`

**Request**: `{ id: uuid }`
**Response** `200`: `{ data: BackupDestination }`

### `POST /api/backupDestinations.create`

**Request**

```json
{
  "name": "string, 1 to 255 characters",
  "provider": "aws_s3 | cloudflare_r2 | backblaze_b2 | wasabi | gcs_interop | minio | s3_compatible",
  "endpoint": "absolute http or https URL",
  "region": "string",
  "bucket": "string",
  "pathPrefix": "string, optional, normalized",
  "addressingStyle": "path | virtual",
  "credentials": { "accessKeyId": "string", "secretAccessKey": "string" } | null
}
```

`credentials` is optional. When `null` or omitted, the server's own identity is used (FR-004). Credentials are validated as a pair.

**Behaviour**
- Permitted for admins, and for collection managers while the workspace toggle allows it (FR-001, FR-033).
- Refused with `400` when the endpoint violates the cloud restrictions in R13.
- The creator is recorded (FR-034).
- Audit event `backup_destinations.create`. The event lists changed field names only.

**Response** `201`: `{ data: BackupDestination }`

### `POST /api/backupDestinations.update`

**Request**: `{ id: uuid, ...same fields as create, all optional }`

**Behaviour**
- Permitted for admins and the creator (FR-034).
- If `credentials` is omitted or `secretAccessKey` is an empty string, the saved secret is kept (FR-006, spec User Story 1 scenario 4). An empty `accessKeyId` with a non-empty secret is refused.
- Changing the endpoint, bucket, region, provider or credentials clears `lastCheckResult`.
- Audit event `backup_destinations.update` with changed field names.

**Response** `200`: `{ data: BackupDestination }`

### `POST /api/backupDestinations.delete`

**Request**: `{ id: uuid }`

**Behaviour**
- Permitted for admins and the creator (FR-034).
- Refused with `409` and a body listing the schedules that use the destination (spec User Story 1 scenario 5, FR-007):

```json
{
  "error": "conflict",
  "message": "This destination is used by 2 schedules.",
  "data": { "schedules": [{ "id": "uuid", "name": "string" }] }
}
```

- Soft delete. Archives already in the destination are not touched.
- Audit event `backup_destinations.delete`.

**Response** `200`: `{ success: true }`

### `POST /api/backupDestinations.check`

Runs the connection check (FR-003). Permitted for the same users as `update`.

**Request**: `{ id: uuid }` or a full destination body (for checking before saving, as in spec User Story 1). A body without `id` is checked but not stored.

**Behaviour**: Runs four steps in order and returns each result. The steps depend on each other, so the first failing step ends the sequence and every later step is reported as `skipped`.

- Step `write`: uploads a small test object under `pathPrefix` with a unique name.
- Step `list`: lists the prefix and confirms the test object is present.
- Step `read`: reads the test object back and compares its content.
- Step `delete`: deletes the test object.

**Response** `200`

```json
{
  "data": {
    "ok": false,
    "steps": [
      { "name": "write", "ok": true },
      { "name": "list", "ok": true },
      { "name": "read", "ok": false, "httpStatus": 403, "message": "<verbatim provider response text>" },
      { "name": "delete", "ok": false, "skipped": true }
    ],
    "checkedAt": "ISO 8601 timestamp"
  }
}
```

- `message` is the storage service's own response text, unchanged (FR-003). It is not rewritten or summarized.
- A decryption failure reports the step `credentials` with the message "Stored credentials cannot be decrypted. The server secret may have changed." It is distinct from a provider error.
- Stored result is saved on the destination when `id` is given (`lastCheckedAt`, `lastCheckResult`).
- A failure increments the `backup_connection_check_failures` metric labelled by provider (FR-043).

## Schedules

### `POST /api/backupSchedules.list`

Lists schedules the caller can see: admins see all; a collection manager sees schedules that include at least one collection they manage, and whole-workspace schedules are visible to admins only.

**Response** `200`: `{ data: BackupSchedule[], pagination }`

### `POST /api/backupSchedules.info`

**Request**: `{ id: uuid }`
**Response** `200`: `{ data: BackupSchedule }`. Includes `nextRunAt`, `lastRunAt`, `lastSuccessAt`, `consecutiveFailures`.

### `POST /api/backupSchedules.create`

**Request**

```json
{
  "name": "string",
  "destinationId": "uuid",
  "collectionIds": ["uuid"],
  "folderPrefix": "string, optional",
  "folderName": "string, optional, defaults to a slug of name",
  "frequency": "hourly | daily | weekly",
  "timeOfDay": "HH:mm, required for daily and weekly",
  "dayOfWeek": "0 to 6, required for weekly",
  "retentionCount": "integer 1 to 365",
  "includeAttachments": "boolean, default true"
}
```

**Behaviour**
- Admins may create any schedule. A collection manager may create a schedule only when every collection in `collectionIds` is managed by them and the workspace toggle allows it (FR-035). An empty `collectionIds` is admin only (FR-009).
- The destination must be visible to the caller (FR-005).
- `folderPath` must be unique within the destination. A collision returns `409` and the second schedule is not saved (FR-016).
- `nextRunAt` is computed from the workspace time zone (R12).
- Hourly frequency requires the plan entitlement (FR-017).
- Audit event `backup_schedules.create`.

**Response** `201`: `{ data: BackupSchedule }`

### `POST /api/backupSchedules.update`

**Request**: `{ id: uuid, ...same fields as create, all optional }`

**Behaviour**
- Permitted for admins, and for any user who can manage at least one collection in the schedule (FR-011). The collection picker in the client only offers collections the caller can see; the server re-checks every id on save.
- Changing `destinationId` is allowed only to a destination the caller can see. Changing `folderName` or `folderPrefix` rechecks uniqueness.
- Changing timing recomputes `nextRunAt`.
- Audit event `backup_schedules.update` with changed field names.

**Response** `200`: `{ data: BackupSchedule }`

### `POST /api/backupSchedules.delete`

**Request**: `{ id: uuid }`
**Behaviour**: Permitted for the same users as `update` (FR-011). Soft delete. Archives are not deleted. The folder stays reserved (data-model.md). Audit event `backup_schedules.delete`.
**Response** `200`: `{ success: true }`

### `POST /api/backupSchedules.pause`

### `POST /api/backupSchedules.resume`

**Request**: `{ id: uuid }`
**Behaviour**: Same permissions as `update`. Resume recomputes `nextRunAt` from now. Audit events `backup_schedules.pause` and `backup_schedules.resume`.
**Response** `200`: `{ data: BackupSchedule }`

### `POST /api/backupSchedules.run`

Run now (FR-012).

**Request**: `{ id: uuid }`

**Behaviour**
- Same permissions as `update`.
- Starts a `manual` run immediately, including for a paused schedule (spec Assumptions).
- If a run is already in progress, returns `409` with message "A backup for this schedule is already running." and starts nothing (FR-012).
- The run row is created in the same transaction as the enqueue; enqueue happens `afterCommit` (AGENTS.md rule for transaction-dependent work).

**Response** `202`: `{ data: BackupRun }`

## Runs

### `POST /api/backupRuns.list`

Run history for a schedule (FR-014) or the workspace.

**Request**: `{ scheduleId?: uuid, type?: "scheduled | manual | restore", limit, offset }`

**Behaviour**
- Visible to admins and to users who can manage a collection in the schedule (spec User Story 6).
- History older than 90 days is never returned, even if not yet pruned (spec User Story 6 scenario 2).
- Restore runs are listed for admins and for managers of the target collection.
- Each run shows `startedAt`, `finishedAt`, duration, `archivePath`, `archiveSize`, `state`, `error`, `verified`, and `sourceLabel` when set.

**Response** `200`: `{ data: BackupRun[], pagination }`

### `POST /api/backupRuns.info`

**Request**: `{ id: uuid }`
**Response** `200`: `{ data: BackupRun }`. For restores, includes `progress` (FR-029).

## Archives

### `POST /api/backupArchives.list`

Lists archives in a destination, newest first (FR-022).

**Request**: `{ destinationId: uuid, scheduleFolderPath?: string, limit, offset }`

**Behaviour**
- Requires read access to every collection in each archive (FR-036). An archive's collections are known only from inside the archive, so the listing reads each archive's metadata. Archives the caller cannot read are omitted, and the response reports how many were omitted. Non-admin callers are limited to a bounded number of archive reads per request.
- Each item: `{ path, scheduleName, sizeBytes, createdAt, hasManifest }`. `scheduleName` and `createdAt` come from the path and manifest where available.
- Retention deletes are never shown as archives.

**Response** `200`: `{ data: ArchiveSummary[], pagination, omitted: number }`

### `POST /api/backupArchives.verify`

Reads the archive and checks its manifest and every checksum without writing anything (FR-027). Used by the restore dialog before the user confirms.

**Request**: `{ destinationId: uuid, path: string }` or `{ uploadId: string }` (see upload below).

**Behaviour**
- Requires read access to every collection in the archive (FR-036).
- Enforces zip limits while reading (FR-031).
- Returns the verification outcome without changing any content.

**Response** `200`

```json
{
  "data": {
    "verified": true,
    "label": "schedule | plain_export",
    "workspaceId": "uuid",
    "scheduleName": "string | null",
    "createdAt": "ISO 8601 timestamp | null",
    "collections": [{ "id": "uuid", "name": "string" }],
    "pageCount": 0,
    "attachmentCount": 0
  }
}
```

**Errors**
- `422` with `"error": "archive_changed"` and message "This archive was changed after it was created." when the signature or any checksum fails, or when a manifest entry is missing (FR-027, FR-025).
- `422` with `"error": "archive_missing"` when the path no longer exists (spec edge case: deleted by retention between listing and starting).
- `413` with `"error": "archive_limit"` when entry count or total size exceeds the limits (FR-031).

### `POST /api/backupArchives.upload`

Starts an upload of a zip file for restore (FR-022). Returns a short-lived upload target, in the same style as the existing file upload used by the JSON import. The upload is stored in the application's file storage and is deleted after use or after the expiry.

**Request**: `{ name: string, contentType: "application/zip", size: integer }`
**Response** `200`: `{ data: { uploadId: string, url: string, headers: object, expiresAt: string } }`

**Behaviour**: `size` above `FILE_STORAGE_WORKSPACE_IMPORT_MAX_SIZE` is refused with `413`. Permitted for members who can create collections (spec User Story 5). Verification (`backupArchives.verify`) and restore still apply their own permission checks.

## Restores

### `POST /api/backupRestores.create`

Starts a restore in the background (FR-029).

**Request**

```json
{
  "mode": "new_collection | in_place",
  "source": { "destinationId": "uuid", "path": "string" } | { "uploadId": "string" },
  "targetCollectionId": "uuid, required for in_place"
}
```

**Behaviour**
- Permission checks, in order (all before any write):
  1. Read access to every collection in the archive, or admin (FR-036).
  2. For `in_place`: manage rights on `targetCollectionId` (FR-037).
  3. For `new_collection`: permission to create collections (existing `createCollection` policy), plus step 1.
- Verification runs first (FR-027). On failure the restore is not started; the response is `422` as for `backupArchives.verify`, and a `failed` restore run is recorded with `verified = false`.
- For `in_place`, an archive whose page identifiers belong to another workspace is refused before any write, with `422` and `"error": "cross_workspace"` (FR-025).
- A second `in_place` restore of the same collection while one runs returns `409` (spec Assumptions).
- An unverified archive (`plain_export`) proceeds and is labelled (FR-028). The run has `verified = false` and `sourceLabel = plain_export`.
- The restore run is created in the same transaction as its record. Work is enqueued `afterCommit`.
- Audit event `backup_runs.restore` with the mode, source and target. The archive path is recorded; secrets are not.

**Response** `202`: `{ data: BackupRun }`. The client follows `backupRuns.info` for progress and the final summary with a link to the collection (FR-029). The summary includes pages and attachments restored and the collection's URL.

## Presenters

- `BackupDestination`: `{ id, name, provider, endpoint, region, bucket, pathPrefix, addressingStyle, hasCredentials, secretLast4, createdBy: {id,name} | null, inUse: boolean, lastCheckedAt, lastCheckResult, createdAt, updatedAt }`. No ciphertext, IV, tag or key version.
- `BackupSchedule`: schedule fields plus `destination: { id, name }`, `collectionIds`, `nextRunAt`, `consecutiveFailures`, `lastRunAt`, `lastSuccessAt`, `paused`.
- `BackupRun`: run fields. `archivePath` appears only to users who may see the schedule or the restore target.
- Collection presenter (existing): gains `lastBackedUpAt`, visible to anyone who can view the collection (spec User Story 6, FR-038).

## Webhooks and events

No webhook events are added in this release. Audit events are recorded through the existing `Event` model and are visible to admins in the audit log.
