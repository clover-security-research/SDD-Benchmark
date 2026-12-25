# API Contract: Scheduled Backups

**Feature**: `001-scheduled-backups` | **Date**: 2026-12-25 | **Data model**: [../data-model.md](../data-model.md)

Outline's API is RPC over `POST /api/<resource>.<method>` with a JSON body, authenticated with a session or API key, validated with zod schemas (`validate` middleware) and answered as `{ data, policies?, pagination? }`. The routes below follow that convention and live in `server/routes/api/backupDestinations/`, `backupSchedules/`, `backupRuns/` and `backupRestores/`.

## Rules that apply to every route

- `auth()` is required. Guests and viewers are always refused.
- `authorize(user, "manageBackups", user.team)` is the first check on every `backupDestinations.*`, `backupSchedules.*` and `backupRuns.*` route; `backupRestores.create` checks `restoreBackups` instead (see there). It is false when the instance switch or the workspace switch is off, when the plan does not include the feature on cloud, and for non-admins when "Collection managers can set up backups" is off.
- Every id in a request (destination, schedule, run, collection, attachment) is loaded with the actor's `teamId` in the `where` clause. A row of another workspace answers `404`, never `403`.
- Permissions are evaluated at request time from freshly loaded collection memberships (`Collection.findByPk(id, { userId })` / `withMembership` scope).
- Mutating routes run inside the `transaction()` middleware and write through `createWithCtx` / `saveWithCtx` / `destroyWithCtx`, which records the audit event with actor and ip.
- Errors use the classes in `server/errors.ts`: `ValidationError` (400), `AuthorizationError` (403), `NotFoundError` (404), a new `ConflictError`-style error for "already in progress" (409), `RateLimitExceededError` (429).
- No response, event, log line or notification contains `secretAccessKey`.

## Presented objects

### BackupDestination

```jsonc
{
  "id": "uuid",
  "name": "Compliance bucket",
  "provider": "s3",              // s3 | r2 | b2 | wasabi | gcs | minio | other
  "endpoint": "https://s3.eu-central-1.amazonaws.com",
  "region": "eu-central-1",
  "bucket": "acme-outline-backups",
  "prefix": "outline",
  "forcePathStyle": false,
  "accessKeyId": "AKIA…WXYZ",    // full value only when policies allow "update"
  "accessKeyIdLastFour": "WXYZ", // null when server credentials are used
  "hasSecret": true,
  "secretUpdatedAt": "2027-02-01T09:12:44.000Z",
  "usesServerCredentials": false,
  "lastCheckedAt": "2027-02-01T09:13:02.000Z",
  "lastCheck": {                  // null until the first check
    "write":  { "ok": true },
    "list":   { "ok": true },
    "read":   { "ok": true },
    "delete": { "ok": true }
  },
  "scheduleCount": 2,
  "createdById": "uuid",
  "createdAt": "…",
  "updatedAt": "…"
}
```

When the viewer cannot update the destination, `accessKeyId` is omitted and only `accessKeyIdLastFour` is present. `secretAccessKey` is never part of the object.

### BackupSchedule

```jsonc
{
  "id": "uuid",
  "name": "Nightly — departments",
  "scope": "collections",          // collections | workspace
  "collectionIds": ["uuid", "…"],  // only collections the viewer can read
  "hiddenCollectionCount": 1,       // collections in the schedule the viewer cannot read
  "destinationId": "uuid",
  "prefix": null,
  "folder": "nightly-departments",
  "frequency": "daily",            // hourly | daily | weekly
  "hour": 2,
  "weekday": null,
  "timezone": "Europe/Berlin",     // the workspace's backup time zone, read only here
  "retentionCount": 30,
  "includeAttachments": true,
  "paused": false,
  "nextRunAt": "2027-02-03T01:00:00.000Z",
  "lastRunAt": "2027-02-02T01:00:04.000Z",
  "lastSuccessAt": "2027-02-02T01:02:10.000Z",
  "consecutiveFailures": 0,
  "createdById": "uuid",
  "createdAt": "…",
  "updatedAt": "…"
}
```

### BackupRun

```jsonc
{
  "id": "uuid",
  "type": "backup",                // backup | restore
  "scheduleId": "uuid",
  "scheduleName": "Nightly — departments",
  "destinationId": "uuid",
  "trigger": "schedule",           // schedule | manual
  "startedById": null,
  "state": "complete",             // queued | running | complete | failed | skipped
  "error": null,                    // short reason, for example "AccessDenied (HTTP 403)"
  "skipReason": null,               // paused | no_collections | disabled
  "archiveKey": "outline/nightly-departments/2027-02-02T01-00-04Z.zip",
  "archiveSize": 48211003,
  "collectionIds": ["uuid"],       // filtered to collections the viewer can read
  "hiddenCollectionCount": 0,
  "mode": null,                     // restores: new_collection | in_place
  "source": null,                   // restores: destination | upload
  "targetCollectionId": null,
  "verification": null,             // restores: verified | unsigned | failed
  "progress": null,
  "summary": null,
  "startedAt": "…",
  "finishedAt": "…",
  "durationMs": 126000,
  "createdAt": "…"
}
```

### Archive (list item)

```jsonc
{
  "key": "outline/nightly-departments/2027-02-02T01-00-04Z.zip",
  "size": 48211003,
  "createdAt": "2027-02-02T01:00:04.000Z", // parsed from the file name
  "scheduleName": "Nightly — departments",  // null when Outline has no record
  "recorded": true,                          // false → shown to admins only
  "collections": [{ "id": "uuid", "name": "Runbooks" }] // only those the viewer manages; all for admins
}
```

## backupDestinations

| Method | Body | Authorization | Result |
|--------|------|---------------|--------|
| `backupDestinations.list` | pagination | `manageBackups` | All destinations of the workspace (FR-009). |
| `backupDestinations.info` | `id` | `read` on destination | One destination. |
| `backupDestinations.create` | `name`, `provider`, `endpoint`, `region`, `bucket`, `prefix?`, `forcePathStyle`, `accessKeyId?`, `secretAccessKey?` | `manageBackups`; keys may be omitted only by an admin on a self-hosted instance with `BACKUPS_ALLOW_SERVER_CREDENTIALS` | Created destination. |
| `backupDestinations.update` | `id` and any of the create fields | `update` on destination | Updated destination. Empty or missing `secretAccessKey` keeps the stored secret. Supplying `accessKeyId` without a secret when none is stored is refused. |
| `backupDestinations.delete` | `id` | `delete` on destination | `{ success: true }`. Refused with "This destination is used by N schedules" while any schedule uses it (FR-013). |
| `backupDestinations.test` | **either** the create fields (unsaved) **or** `id` plus optional overrides | unsaved: `manageBackups`; with `id`: `update` on destination | Check result, see below. Rate limited to 5 per minute per person. |
| `backupDestinations.archives` | `id`, `cursor?`, `limit?` (≤ 100) | `read` on destination | Archive list items, newest first, filtered per research D21. `pagination.nextCursor` when more keys exist. |

Validation common to create, update and test:

- `endpoint`: `http` or `https` URL with a host; refused when it is or resolves to a private, loopback, link-local or unspecified address (always on cloud; unless allowed by `ALLOWED_PRIVATE_IP_ADDRESSES` when self-hosted); cloud-metadata addresses are always refused; refused when endpoint and bucket are Outline's own storage. The check happens before any request is sent to the address.
- `prefix`: key validation rules (no `..`, no leading or trailing `/`, no empty segment, no control characters).
- `accessKeyId` and `secretAccessKey`: both or neither.
- An unsaved test never falls back to a stored secret or to server credentials unless the actor could create such a destination.

### Check result (`backupDestinations.test`)

```jsonc
{
  "data": {
    "ok": false,
    "steps": [
      { "step": "write",  "ok": false, "status": 403, "code": "SignatureDoesNotMatch",
        "message": "The request signature we calculated does not match the signature you provided." },
      { "step": "list",   "ok": false, "skipped": true },
      { "step": "read",   "ok": false, "skipped": true },
      { "step": "delete", "ok": false, "skipped": true }
    ],
    "checkedAt": "2027-02-01T09:13:02.000Z"
  }
}
```

- Each step has a 20 second limit; a timeout is reported as `code: "Timeout"`.
- `message` is plain text, at most 4,000 characters, and exists only in this response. The client renders it as text.
- With `id`, `lastCheckedAt` and `lastCheck` (without messages) are saved on the destination. This write does not create an audit event.
- The test object has a unique name and is deleted whenever the write may have succeeded, including after a later step fails.

## backupSchedules

| Method | Body | Authorization | Result |
|--------|------|---------------|--------|
| `backupSchedules.list` | pagination, `destinationId?` | `manageBackups` | Schedules the actor can `read`. Non-admins never receive `workspace` schedules or schedules in which they manage no collection. |
| `backupSchedules.info` | `id` | `read` on schedule | One schedule. |
| `backupSchedules.create` | `name`, `scope`, `collectionIds?`, `destinationId`, `prefix?`, `frequency`, `hour?`, `weekday?`, `retentionCount`, `includeAttachments?` | `manageBackups`; `scope: workspace` admin only; `backup` on **every** submitted collection; `read` on destination | Created schedule with `nextRunAt`. |
| `backupSchedules.update` | `id` and any of: `name`, `frequency`, `hour`, `weekday`, `retentionCount`, `includeAttachments`, `destinationId`, `prefix`, `scope`, `collectionIds` | see field rules below | Updated schedule. |
| `backupSchedules.pause` | `id` | `update` on schedule | Schedule with `paused: true`. |
| `backupSchedules.resume` | `id` | `update` on schedule | Schedule with `paused: false` and a new `nextRunAt`. |
| `backupSchedules.run` | `id` | `run` on schedule | The new `BackupRun` in state `queued`. `409` "A run is already in progress" when one is queued or running; nothing is started. |
| `backupSchedules.delete` | `id` | `delete` on schedule | `{ success: true }`. Archives at the destination are not touched. |

Field rules for `backupSchedules.update` (FR-020, FR-021):

| Field | Required authority |
|-------|--------------------|
| `name`, `frequency`, `hour`, `weekday`, `retentionCount`, `includeAttachments` | `update` on schedule (admin, or manages at least one of its collections) |
| `destinationId`, `prefix` | `redirect` on schedule (admin, or manages every collection in it) and `read` on the new destination |
| `collectionIds` | For each added id: `backup` on that collection. For each removed id: `backup` on that collection. The result must contain at least one collection. Admins may add or remove any non-personal collection. |
| `scope` | Changing to or from `workspace`: admin only. |

Other validation:

- `scope: collections` with an empty or missing `collectionIds` is refused; it is never interpreted as the whole workspace.
- Every collection must belong to the workspace, must not be personal and must not be deleted.
- `frequency: hourly` on cloud requires the Enterprise entitlement.
- `daily` requires `hour`; `weekly` requires `hour` and `weekday`.
- `retentionCount` 1 – 365.
- Folder rules per research D11: a name-derived folder that clashes gets a suffix; an explicit `prefix` that clashes or nests with another schedule's folder is refused with "Another schedule already writes to this folder".
- A rename does not change `folder` (existing archives stay where retention can find them).

## backupRuns

| Method | Body | Authorization | Result |
|--------|------|---------------|--------|
| `backupRuns.list` | `scheduleId?`, `type?`, pagination | with `scheduleId`: `read` on schedule. Without: admins get all runs, others get their own restore runs | Runs started in the last 90 days, newest first. |
| `backupRuns.info` | `id` | `read` on run | One run (used to poll restore progress when the socket is unavailable). |

## backupRestores

| Method | Body | Authorization | Result |
|--------|------|---------------|--------|
| `backupRestores.create` | `source`: `{ destinationId, key }` **or** `{ attachmentId }`; `mode`: `new_collection` \| `in_place`; `targetCollectionId?` (in place); `sourceCollectionId?` (in place, when the archive has several collections); `permission?` (new collection, default private) | see below | The new restore `BackupRun` in state `queued`. Rate limited to 10 per minute per person. |

Authorization and validation for `backupRestores.create`:

- Always: `restoreBackups` on the team — backups are available for the workspace, and the actor is an admin or, while "Collection managers can set up backups" is on, a member (never a guest or viewer).
- `new_collection`: additionally `createCollection` on the team (FR-041).
- `in_place`: `restoreFromBackup` on the target collection (admin, or manages it; a personal collection only for its owner). `409` "A restore of this collection is already in progress" when one is active.
- Destination source: `read` on the destination; `key` must lie under the destination's prefix, pass key validation and match the archive name pattern; non-admins additionally need a recorded run for that key containing a collection they manage (the same rule as the archive list).
- Upload source: the attachment must have `preset = backupRestore`, `userId` = actor, `teamId` = actor's team. Anything else answers `404`.
- The request only validates and enqueues. Verification of the archive, filtering to the collections the actor manages and all writes happen in `BackupRestoreTask`; a verification failure ends the run as `failed` with `verification: "failed"` and `error: "This archive was changed after it was created"`.
- Audit event `backupRuns.restore` with `data: { mode, source, targetCollectionId }`.

Uploading an archive uses the existing `attachments.create` with `preset: "backupRestore"` and `contentType: "application/zip"`; the size limit is `FILE_STORAGE_WORKSPACE_IMPORT_MAX_SIZE`.

## Changes to existing routes

| Route | Change |
|-------|--------|
| `teams.update` | `preferences` accepts `scheduledBackups` (boolean), `membersCanManageBackups` (boolean), `backupTimezone` (valid IANA zone). Admin only, as today. Changing the time zone recomputes `nextRunAt` of active schedules. |
| `collections.info` | `data.lastBackedUpAt` (ISO date or null) for everyone who can read the collection (FR-051). Policies gain `backup` and `restoreFromBackup`. |
| `auth.info` / team policies | Team policy gains `manageBackups` and `restoreBackups`. |
| `attachments.create` | Accepts `preset: "backupRestore"` when the actor has `restoreBackups` on the team; stores the preset. |
| `events.list` | `auditLog: true` includes the new event names. |

## Real-time events (Socket.IO)

| Event | Room | Payload | Purpose |
|-------|------|---------|---------|
| `backupRuns.create`, `backupRuns.update` (restore runs) | `user-<startedById>` | presented run | Restore progress and summary for the person who started it. |
| `backupRuns.create`, `backupRuns.update` (backup runs) | `team-<teamId>` | `{ id, scheduleId }` | Clients that have the schedule loaded refetch the run through `backupRuns.info`, which applies the policy. |
| `backupSchedules.update` | `team-<teamId>` | `{ id }` | Clients that have the schedule loaded refetch it. |
| `collections.backed_up` | `collection-<collectionId>` | `{ id, lastBackedUpAt }` | Overview indicator (FR-051). |

Payloads sent to shared rooms contain ids and a timestamp only, so no schedule, destination or archive detail reaches people who cannot read it.

## Audit events

`backupDestinations.create`, `backupDestinations.update`, `backupDestinations.delete`, `backupSchedules.create`, `backupSchedules.update`, `backupSchedules.delete`, `backupSchedules.pause`, `backupSchedules.resume`, `backupSchedules.run`, `backupRuns.restore`.

Each carries `actorId`, `ip` and `changes` (names and values of changed non-secret fields). A changed secret appears only as `data.secretChanged: true`. Check connection responses and storage error text are never part of an event.

## Notifications

`NotificationEventType.BackupFailed` (`backups.failed`): in-app notification linking to Settings → Backups for the schedule, and the email `BackupFailedEmail` with the schedule name and the short reason. Sent once when a schedule reaches three consecutive failed (or skipped-for-no-collections) runs; not sent again until a run completes and a new streak reaches three.
