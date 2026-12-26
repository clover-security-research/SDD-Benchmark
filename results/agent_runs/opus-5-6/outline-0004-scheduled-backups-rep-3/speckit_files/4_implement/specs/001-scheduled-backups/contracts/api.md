# API Contract: Scheduled Backups

All methods are `POST /api/<method>` with a JSON body, following the existing RPC style: validated by Zod in `schema.ts`, `{ data, policies, pagination }` responses, and errors from `server/errors.ts`. Dates are ISO 8601.

**Common rules**

- `404` for an item that does not exist, is in another workspace, or that the caller may not see. The three are identical.
- `403` when the caller can see the item but may not perform the change; the message explains why. Also when backups are off or unavailable, or the caller is not eligible.
- Permissions are in [data-model.md](../data-model.md#who-may-do-what). They apply equally to sessions, API keys and OAuth.
- No response contains a secret access key.

## Destinations

| Method | Body | Result |
|---|---|---|
| `backupDestinations.list` | pagination | Destination[] |
| `backupDestinations.info` | `id` | Destination |
| `backupDestinations.create` | settings | Destination |
| `backupDestinations.update` | `id`, any settings | Destination |
| `backupDestinations.delete` | `id` | `{ success: true }` |

Settings: `name`, `provider`, `endpoint`, `region`, `bucket`, `prefix?`, `forcePathStyle?`, `accessKeyId?`, `secretAccessKey?`, `useServerCredentials?`.

```json
{
  "id": "…", "name": "Company backups", "provider": "s3",
  "endpoint": "https://s3.eu-west-1.amazonaws.com", "region": "eu-west-1",
  "bucket": "acme-outline", "prefix": "outline", "forcePathStyle": false,
  "useServerCredentials": false,
  "accessKeyId": "AKIA…WXYZ", "accessKeyIdLast4": "WXYZ",
  "hasSecret": true, "secretUpdatedAt": "2027-01-11T09:00:00.000Z",
  "insecure": false, "scheduleCount": 2,
  "lastCheckedAt": null, "lastCheckResult": null,
  "createdBy": { "id": "…", "name": "…" },
  "createdAt": "…", "updatedAt": "…"
}
```

`accessKeyId` is present only for people who may edit the destination. The web client reads `accessKeyIdLast4` only.

`400` cases: exactly one key supplied; no keys where they are required; the secret missing after a change of endpoint, bucket or access key id; an address that is not allowed; `http` on cloud; Outline's own bucket; a prefix change that makes schedule folders overlap; deletion while a schedule uses it (the message gives the count).

Saving validates the current DNS result for early feedback. The connection rule in research R4 remains the real control.

## Connection checks

| Method | Body | Result | Limit |
|---|---|---|---|
| `backupChecks.create` | `destinationId?` plus any settings | `{ id }` | 10 per minute |
| `backupChecks.info` | `id` | Check | default |

With `destinationId`, omitted settings come from the saved destination, under the same secret re-entry rule as update, and the caller must be allowed to edit it. When nothing is overridden, any eligible person may check it. A check is readable only by its creator for 10 minutes.

```json
{
  "id": "…", "state": "completed", "success": false, "insecure": false,
  "steps": [
    { "name": "write",  "status": "failed", "httpStatus": 403, "code": "SignatureDoesNotMatch", "message": "The request signature we calculated does not match…" },
    { "name": "list",   "status": "skipped" },
    { "name": "read",   "status": "skipped" },
    { "name": "delete", "status": "skipped" }
  ],
  "leftoverPath": null
}
```

`state`: `pending`, `running`, `completed`. Step `status`: `pending`, `passed`, `failed`, `skipped`. A reply that is not from an S3-compatible service has `httpStatus` and `contentType` and no `code`.

## Schedules

| Method | Body | Notes |
|---|---|---|
| `backupSchedules.list` | pagination, `destinationId?` | |
| `backupSchedules.info` | `id` | |
| `backupSchedules.create` | fields below | |
| `backupSchedules.update` | `id`, `addCollectionIds?`, `removeCollectionIds?`, other fields | |
| `backupSchedules.delete` | `id` | Archives are not touched |
| `backupSchedules.run` | `id` | Returns the run; 10 per hour |
| `backupSchedules.pause`, `.resume` | `id` | |
| `backupSchedules.confirm` | `id` | Releases a hold |

Fields: `name`, `scope` (`collections` or `workspace`), `collectionIds` (create only; required and non-empty for `collections`, rejected for `workspace`), `destinationId`, `prefix?`, `frequency`, `timeOfDay?`, `dayOfWeek?`, `retentionCount`, `includeAttachments?`.

Updates add and remove collections instead of replacing the list, because a caller may not be able to see the whole list and must not remove hidden ones by accident. Changing scope to `collections` needs `addCollectionIds`.

The response has the fields above plus `folder`, `collections` (id and name, only those the caller can read), `hiddenCollectionCount`, `timezone`, `nextRunAt`, `lastRunAt`, `lastSuccessAt`, `pausedAt`, `pausedReason`, `heldAt`, `heldReason`, `activeRunId`, `createdBy`.

`backupSchedules.run` returns `422` if a run is in progress or the schedule is held. A paused schedule may be run by hand. Resuming a schedule paused for its plan returns `403` until the plan allows it.

## Runs

| Method | Body |
|---|---|
| `backupRuns.list` | `scheduleId?`, `type?`, pagination; newest first |
| `backupRuns.info` | `id` |

Fields: `id`, `type`, `state`, `trigger`, `scheduleId`, `scheduleName`, `startedBy`, `startedAt`, `finishedAt`, `durationMs`, `path`, `size`, `error`, `warning`, `omittedCollections`, `hiddenOmittedCount`. Restores add `restoreMode`, `verification`, `targetCollectionId`, `collectionUrl`, `pagesTotal`, `pagesDone`, `attachmentsTotal`, `attachmentsDone`, and `summary`:

```json
{
  "updated": 210, "undeleted": 300, "created": 4, "skipped": 3, "failed": 0,
  "addressChanged": 1, "attachmentsReused": 80, "attachmentsUploaded": 5,
  "attachmentsMissing": 0, "pinsNotRestored": 0,
  "items": [{ "title": "Leave policy", "outcome": "skipped" }],
  "itemsTruncated": false
}
```

`items` has up to 500 skipped, failed or changed-address pages. It gives no location or reason that reveals another collection.

## Archives and restore

| Method | Body | Result | Limit |
|---|---|---|---|
| `backupArchives.list` | `destinationId`, pagination | Archive[] | 25 per minute |
| `backupInspections.create` | `destinationId` + `path`, or `attachmentId` | `{ id }` | 10 per minute |
| `backupInspections.info` | `id` | Inspection | default |
| `backupArchives.restore` | below | Run | 10 per hour |

Archive: `path`, `scheduleName`, `runAt`, `size`, `recorded`, `collections` (id, name, exists; managed ones only for non-admins). Sorted newest first. At most 10,000 objects are read per listing, and `truncated` is returned if there are more. The object listing is cached for 60 seconds.

Inspection: `state`, `verification` (`verified` or `external`), `createdAt`, `collections` (id, name, page count), `error`. Only admins may inspect archives without a record.

`backupArchives.restore` overwrites pages, so it is deliberately not a `*.create` method: `AuthenticationHelper` gives those the `create` scope, and everything unlisted needs `write`.

Body:

| Field | Rule |
|---|---|
| `destinationId` + `path`, or `attachmentId` | Exactly one source. `path` must be inside the destination prefix after normalization. The attachment must be the caller's own unexpired upload, with an expiry and no document |
| `collectionId` | Which archived collection. Required if there is more than one |
| `mode` | `new` or `in_place` |
| `targetCollectionId` | `in_place` only. Defaults to the archived collection if it still exists |
| `confirmExternal` | Must be `true` for an external archive. If it is missing, the run fails before writing |

`422` if an in-place restore of the target is already running. A path the caller may not use gives the same `404` as a missing file. Progress is read with `backupRuns.info` and pushed over the websocket.

## Changes to existing methods

- `collections.*`: `lastBackedUpAt` on non-public collection responses.
- `teams.update`: accepts the three new preferences. `team` responses include the `createBackup` policy.
- `attachments.create`: accepts the `backupRestore` preset.
- `events.list` with `auditLog`: returns the events below.

## Events

Audit events, with actor, IP and `data.changedFields` where relevant: `backupDestinations.create|update|delete`, `backupSchedules.create|update|delete|run|pause|resume|confirm`, `backupArchives.restore`.

Realtime only, not stored: `backupRuns.update`. It is sent only to the person who started the run, and contains only `id`, `state` and progress. Clients call `backupRuns.info` for the rest, and the settings page refetches scheduled runs when opened.

These events are not offered to webhook subscriptions in this release. `DeliverWebhookTask` lists them as ignored, so that subscriptions to all events do not fail.
