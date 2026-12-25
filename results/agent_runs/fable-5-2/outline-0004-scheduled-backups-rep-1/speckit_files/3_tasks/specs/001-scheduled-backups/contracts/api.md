# Contract: Backup API

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md) | **Permissions**: [permissions.md](./permissions.md)

All endpoints follow the existing RPC conventions: `POST /api/<name>`, JSON body, validated with a zod schema in the route's `schema.ts`, standard `auth()` middleware (session, API key and OAuth alike), responses shaped `{ data, policies?, pagination? }`, errors from `server/errors.ts`.

Rules that apply to every endpoint:

- **Availability**: when the feature is unavailable for the instance or workspace (research R16), every endpoint except `backups.info` answers `403 authorization_error`. When "Enable scheduled backups" is off, read and write endpoints still work for admins so settings are not lost, but `backupSchedules.run` and `backupRestores.create` are refused.
- **Access**: the caller must be able to set up backups (FR-050), unless a row in [permissions.md](./permissions.md) says otherwise. Guests and viewers are always refused.
- **Workspace isolation**: every id in a request is resolved within the caller's workspace. An id from another workspace is `404 not_found`.
- **Secrets**: no response, event or error contains `secretAccessKey`.
- **Storage errors**: wherever `StorageError` appears it is `{ status?: number, code?: string, message: string }`, plain text, message at most 8 KB.
- **Audit**: endpoints marked *audited* record an event with actor, IP and changed fields (FR-054).

## Shapes

```text
BackupDestination {
  id, name, provider, endpoint, region, bucket, prefix, forcePathStyle,
  accessKeyId            // full for editors; last four characters otherwise
  hasSecret: boolean, secretUpdatedAt: string | null,
  useServerCredentials: boolean,
  lastCheckedAt: string | null, lastCheckResult: CheckResult | null,
  scheduleCount: number,
  createdById: string | null, createdAt, updatedAt
}

CheckResult {
  ok: boolean,
  steps: [{ step: "write"|"list"|"read"|"delete",
            status: "passed"|"failed"|"not_run",
            durationMs?: number, error?: StorageError }]   // always four, in order
}

BackupSchedule {
  id, name, scope: "collections"|"workspace",
  collectionIds: string[],        // only collections the caller can read
  otherCollectionCount: number,   // collections in the schedule the caller cannot read (FR-023)
  destinationId, destination: { id, name, bucket } ,
  folder, frequency, timeOfDay: number | null, dayOfWeek: number | null,
  hourlyMinute: number | null,    // read-only, for display
  timezone: string,               // the workspace time zone, read-only
  retentionCount, includeAttachments,
  pausedAt: string | null, nextRunAt: string | null,
  lastRunAt: string | null, lastSuccessAt: string | null,
  consecutiveFailures: number,
  createdById: string | null, createdAt, updatedAt
}

BackupRun {
  id, type: "backup"|"restore", trigger: "schedule"|"manual",
  scheduleId: string | null, destinationId: string | null, userId: string | null,
  state: "pending"|"running"|"complete"|"failed"|"skipped",
  skipReason: "paused"|"no_collections" | null,
  errorCode: string | null, error: string | null,
  archiveKey: string | null, archiveSize: number | null,
  mode: "new_collection"|"in_place" | null,
  collectionId: string | null,
  verification: "verified"|"tampered"|"external" | null,
  progress: { documentsTotal, documentsDone, attachmentsTotal, attachmentsDone } | null,
  summary: RestoreSummary | null,
  startedAt: string | null, finishedAt: string | null, createdAt
}

RestoreSummary {
  updated: number, restored: number, created: number, moved: number,
  skippedCount: number,
  skipped: [{ title: string, reason: "id_unavailable"|"invalid_content"|"attachment_missing" }],   // one generic reason for ids held elsewhere (FR-044)
  urlChanged: [{ id: string, title: string }]
}

BackupArchive {
  key: string,                 // object key relative to the bucket
  size: number, createdAt: string,
  scheduleId: string | null, scheduleName: string | null,
  runId: string | null,
  collections: [{ id: string, name: string | null }] | null   // null when unknown
}
```

`archiveChecksum` and `collectionIds` are stored on runs but not presented.

## backups.info

Tells the app what to show. Available to any authenticated member.

- **Request**: `{}`
- **Response**: `{ data: { available, enabled, canSetUp, isAdmin, hourlyAvailable, serverCredentialsAllowed, collectionManagersCanBackup, timezone, maxArchiveSize } }`

`serverCredentialsAllowed` is true only for admins on instances where the operator enabled it. The two workspace toggles and the time zone are changed through the existing `team.update` endpoint and its `preferences` object (admin only), which already records an audit event.

## Destinations

| Endpoint | Request | Response | Notes |
|---|---|---|---|
| `backupDestinations.list` | pagination | `BackupDestination[]` | Everyone who can set up backups sees all destinations (FR-009). |
| `backupDestinations.info` | `{ id }` | `BackupDestination` | |
| `backupDestinations.create` | `{ name, provider, endpoint, region, bucket, prefix?, forcePathStyle, accessKeyId?, secretAccessKey?, useServerCredentials? }` | `BackupDestination` | *Audited.* Validation per data model. `400` when the endpoint address is not allowed (FR-003). |
| `backupDestinations.update` | `{ id, …any create field }` | `BackupDestination` | *Audited.* `400 validation_error` "Enter the secret access key again to change the endpoint, bucket, addressing style or access key." when FR-011 applies. |
| `backupDestinations.delete` | `{ id }` | `{ success: true }` | *Audited.* `400` when schedules use it. Error `data` carries `{ scheduleCount, schedules: [{ id, name }] }` limited to schedules the caller may read (Story 1, scenario 8). |
| `backupDestinations.check` | `{ id }`, or `{ id, …overrides }`, or the full create body without `name` | `CheckResult` | Rate limited per person and per workspace (FR-007). Up to 80 seconds. Overrides that would trigger FR-011 require `secretAccessKey`. Result saved when `id` is given without overrides. Always `200` when the check ran; individual steps carry failures. |

## Schedules

| Endpoint | Request | Response | Notes |
|---|---|---|---|
| `backupSchedules.list` | `{ collectionId?, destinationId? }`, pagination | `BackupSchedule[]` | Returns only schedules the caller may read. With `collectionId`, the caller must manage that collection (FR-024). |
| `backupSchedules.info` | `{ id }` | `BackupSchedule` | |
| `backupSchedules.create` | `{ name, scope, collectionIds?, destinationId, folder?, frequency, timeOfDay?, dayOfWeek?, retentionCount, includeAttachments? }` | `BackupSchedule` | *Audited.* `scope: "workspace"` forbids `collectionIds` and requires admin. `scope: "collections"` requires one or more ids, each manageable by the caller. `400` when the folder is taken on that destination. |
| `backupSchedules.update` | `{ id, name?, frequency?, timeOfDay?, dayOfWeek?, destinationId?, folder?, retentionCount?, includeAttachments?, scope? }` | `BackupSchedule` | *Audited.* Fields are split into two permission groups; see [permissions.md](./permissions.md). A request touching a restricted field without the right is refused as a whole with "An admin or a manager of all its collections is needed." |
| `backupSchedules.add_collection` | `{ id, collectionId }` | `BackupSchedule` | *Audited.* Requires `backup` on the collection (FR-022). |
| `backupSchedules.remove_collection` | `{ id, collectionId }` | `BackupSchedule` | *Audited.* Allowed for a manager of that collection, an admin, or a manager of every collection (FR-021). Works from the collection's backup information too (FR-024). |
| `backupSchedules.pause` | `{ id }` | `BackupSchedule` | *Audited* as an update. |
| `backupSchedules.resume` | `{ id }` | `BackupSchedule` | *Audited* as an update. Recomputes `nextRunAt`. |
| `backupSchedules.run` | `{ id }` | `{ data: BackupRun, started: boolean }` | *Audited.* When a run is in progress, `started` is false and `data` is that run (FR-026). |
| `backupSchedules.delete` | `{ id }` | `{ success: true }` | *Audited.* Archives in the bucket are not deleted. |

## Runs

| Endpoint | Request | Response | Notes |
|---|---|---|---|
| `backupRuns.list` | `{ scheduleId }` or `{ type: "restore", collectionId? }`, pagination | `BackupRun[]` | Schedule history needs `read` on the schedule (FR-029). Restore runs are visible to admins and to the person who started them. |
| `backupRuns.info` | `{ id }` | `BackupRun` | Same rule. Used for polling fallback when the websocket is unavailable. |

## Archives and restore

| Endpoint | Request | Response | Notes |
|---|---|---|---|
| `backupArchives.list` | `{ destinationId, cursor? , limit? }` | `BackupArchive[]`, newest first | Filtered per FR-039 on the server. Only keys under the destination's prefix that match the archive name pattern. |
| `backupArchives.inspect` | `{ destinationId, key }` or `{ attachmentId }` | `{ hasManifest: boolean, known: boolean, size, collections: [{ path, id: string | null, name: string | null }] }` | A preview for the dialog. Reads only the zip directory and manifest entries. Not a verification result; the restore task verifies in full. Same entitlement as restoring. |
| `backupRestores.create` | `{ source: { destinationId, key } | { attachmentId }, mode, targetCollectionId?, archiveCollectionPath?, confirmUnverified? }` | `BackupRun` | *Audited.* See below. |

### backupRestores.create

Synchronous checks, before a run is created:

1. `key` is inside the destination's normalized prefix and matches the archive name pattern, or `attachmentId` is an unexpired `BackupRestore` upload made by the caller in this workspace (FR-040).
2. `mode: "new_collection"` requires admin or `createCollection` on the team. `mode: "in_place"` requires `targetCollectionId` and `restoreBackup` on it (FR-042).
3. If a run record exists for the archive, the caller is entitled to every collection on it (FR-039). A whole-workspace archive requires admin.
4. No other in-place restore is running for the target (FR-049); otherwise `400` "A restore is already in progress for this collection."

Checks in the background task, before anything is written; a failure ends the run as `failed` with the given `errorCode`:

| Condition | `errorCode` | Message |
|---|---|---|
| Classified `tampered` | `archive_changed` | "This archive was changed after it was created" |
| Classified `external` and `confirmUnverified` is not true | `confirmation_required` | "This archive was created outside Scheduled Backups. Its contents cannot be verified." |
| Classified `external`, from a destination, caller not admin | `not_permitted` | |
| Verified manifest lists a collection the caller does not manage, caller not admin | `not_permitted` | |
| Archive or its entries exceed the limits | `archive_too_large` | |
| `in_place` and `archiveCollectionPath` is missing while the archive has several collections, or names no collection in the archive | `collection_required` | |
| Storage failure | `storage_error` | `StorageError.message` |

`archiveCollectionPath` is the path of the collection's JSON file inside the zip, as returned by `inspect`. It may be omitted when the archive has one collection.

## Changes to existing endpoints

| Endpoint | Change |
|---|---|
| `collections.info`, `collections.list` and other collection responses | Add `lastBackedUpAt: string | null` (FR-032). |
| `attachments.create` | Accept `preset: "backupRestore"`; authorized for people who may start a restore; size limit of `workspaceImport`. |
| `team.update` | `preferences` accepts `backupsEnabled`, `collectionManagersCanBackup`, `timezone`. |
| `auth.info` / team presenter | No change beyond the preference values above. |

## Websocket events

Sent through `WebsocketsProcessor`, never persisted to the audit log.

| Event | Room | Payload | Purpose |
|---|---|---|---|
| `backupRuns.update` | the starting user for restores; team admins and readers of the schedule for backups | `BackupRun` | Live run history and restore progress (FR-048). |
| `backupSchedules.update` | people who may read the schedule | `{ id }`; the client refetches so per-viewer redaction (FR-023) is applied by the API | Keeps lists current. |
| `collections.update` (existing shape) | the collection's room | `{ id, lastBackedUpAt }` | "Last backed up" without reload (FR-032). |

## Notifications

| Event type | Recipients | Channels | Trigger |
|---|---|---|---|
| `backups.failed` | Workspace admins; the creator if active and still able to read the schedule | app, email | Third consecutive failure, once per streak (FR-030). |
| `backups.schedule_empty` | Workspace admins | app, email | A collection-scoped schedule is due with no collections (Story 6, scenario 3). Once until collections are added. |
| `backups.destination_review` | Workspace admins | app, email | The person who added a destination in use can no longer set up backups (FR-014). |

Notification text never contains secrets; storage error text is included as plain text within the 8 KB bound.
